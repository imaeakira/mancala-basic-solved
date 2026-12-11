# R9: selecting settings never discards the active board. Direct navigation by default.
import json, re, sys, threading, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
from test_adult_visual_browser import launch, freeze, advance, pending, thaw
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import INITIAL, sow
OUT=ROOT/'evidence/adult_r9'
BRIDGE='--bridge' in sys.argv

class Quiet(Handler):
    def log_message(self,*args):pass

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    url=f'http://127.0.0.1:{server.server_port}/';errors=[];requests=[]
    def boot(p,tab=''):
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:requests.append(r.url))
        if not BRIDGE:
            p.goto(url+'adult.html'+('#'+tab if tab else ''));return
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target;requests.append(target)
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/adult.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'site/style.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="app.mjs"></script>','')
        p.set_content(html)
        p.evaluate('''tab=>{if(tab)location.hash=tab;window.fetch=async(path,opt={})=>{const r=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}}''',tab)
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'))
        p.add_script_tag(content=code)
    def go(p,tab):
        p.locator(f'nav [data-tab={tab}]').click()
        expect(p.locator(f'nav [data-tab={tab}]')).to_have_attribute('aria-current','page')
    def ring(board):
        return board.locator('[data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')
    def snap(p,selector='.board',history='.history'):
        return dict(ring=ring(p.locator(selector)),history=p.locator(history).all_text_contents(),
                    slots=p.locator(selector+' [data-slot]').evaluate_all('xs=>xs.map(x=>[x.dataset.slot,x.dataset.player,x.disabled])'))
    def button(p,name):return p.get_by_role('button',name=name,exact=True)
    def choices(p,human,level):
        p.get_by_label('自分の手番').select_option(str(human))
        p.get_by_label('対局相手').select_option(str(level))
    def labels(p,seat,opponent):
        expect(p.get_by_label('自分の手番')).to_have_attribute('aria-label',f'次の自分の手番（今：{seat}）')
        expect(p.get_by_label('対局相手')).to_have_attribute('aria-label',f'次の対局相手（今：{opponent}）')
    def ready(p):expect(p.locator('.board .pit:enabled').first).to_be_enabled(timeout=20000)
    def record(p):
        with p.expect_download() as dl:button(p,'棋譜を書き出す').click()
        return json.loads(Path(dl.value.path()).read_text(encoding='utf-8'))
    def hold_ai(p):
        # Pause only the 180ms opponent callback, before the move. No polling
        # race between the test and an automatically advancing opponent.
        p.evaluate('''()=>{const native=window.setTimeout.bind(window);window.__aiQueue=[];
          window.setTimeout=(fn,ms,...args)=>ms===180?(window.__aiQueue.push(()=>fn(...args)),0):native(fn,ms,...args);
          window.__releaseAI=()=>window.__aiQueue.shift()()}''')
    try:
        with sync_playwright() as pw:
            b=launch(pw)
            for tag,width,height,touch in [('pc',1366,657,False),('phone',390,844,True)]:
                p=b.new_page(viewport={'width':width,'height':height},device_scale_factor=1,has_touch=touch,is_mobile=touch,reduced_motion='reduce',accept_downloads=True)
                boot(p);ready(p);labels(p,'先手','入門')
                # Even before the first move, both selectors are next-match only.
                before=snap(p);choices(p,1,2);assert snap(p)==before
                labels(p,'先手','入門');choices(p,0,0)
                p.locator('.board [data-slot="2"]').click();expect(p.locator('.history span')).to_have_count(1);ready(p)
                before=snap(p);p.evaluate('window.__boardBefore=document.querySelector(".board")')
                choices(p,1,2);labels(p,'先手','入門')
                assert snap(p)==before and p.evaluate('window.__boardBefore===document.querySelector(".board")')
                assert p.locator('.board .pit:enabled').count()>0
                expect(p.get_by_label('自分の手番')).to_have_value('1')
                expect(p.get_by_label('対局相手')).to_have_value('2')
                p.evaluate('scrollTo(0,0)');assert p.evaluate('scrollY')==0
                p.wait_for_function('()=>{const r=document.querySelector(".board").getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&r.left>=0&&r.right<=innerWidth}')
                p.screenshot(path=str(OUT/f'{tag}_pending.png'),animations='disabled')
                assert record(p)['moves']==[3] and record(p)['human']==0
                # Tab re-render and a subsequent legal move still use the active settings.
                go(p,'learn');go(p,'play');labels(p,'先手','入門');assert snap(p)==before
                hold_ai(p);p.evaluate('Math.random=()=>0')
                p.locator('.board [data-slot="0"]').click()
                expect(p.locator('.history span')).to_have_count(2)
                p.wait_for_function('window.__aiQueue.length===1')
                before=snap(p);choices(p,0,4);choices(p,1,2)
                assert snap(p)==before and p.evaluate('window.__aiQueue.length')==1
                p.evaluate('window.__releaseAI()')
                expect(p.locator('.history span')).to_have_count(3)
                expect(p.get_by_text('相手の直前の判断：入門：ランダム')).to_be_visible()
                # Explicit start applies both values, and only then schedules the first AI move.
                button(p,'新規対局開始').click();labels(p,'後手','中級')
                expect(p.locator('.history span')).to_have_count(0)
                p.wait_for_function('window.__aiQueue.length===1')
                p.evaluate('window.__releaseAI()')
                expect(p.locator('.history span').first).to_contain_text('先手')
                expect(p.get_by_text('相手の直前の判断：中級：4手読み（推定）')).to_be_visible()
                p.close();print(f'PASS {tag}: selection at start/midgame/AI pending, board/history/record preserved, explicit start applies settings',flush=True)
            # Frozen animation retains its exact DOM, hand counter, callback, and eventual result.
            p=b.new_page(viewport={'width':1366,'height':657});boot(p);ready(p);freeze(p)
            p.locator('.board [data-slot="2"]').click();advance(p,0);advance(p,330)
            expect(p.locator('.hand-count')).to_have_attribute('data-remaining','3')
            before=snap(p);p.evaluate('window.__boardBefore=document.querySelector(".board")')
            choices(p,1,1);assert snap(p)==before and pending(p)==1
            assert p.evaluate('window.__boardBefore===document.querySelector(".board")')
            expect(p.locator('.hand-count')).to_have_attribute('data-remaining','3')
            advance(p,2000);thaw(p);ready(p);child,same,last,goals=sow(INITIAL,2)
            assert same and ring(p.locator('.board'))==list(child[:6])+[goals[0]]+list(child[6:])+[goals[1]]
            labels(p,'先手','入門')
            button(p,'途中盤面から開始').click();labels(p,'後手','初級')
            p.close();print('PASS frozen animation and explicit small-table start',flush=True)
            p=b.new_page(viewport={'width':1366,'height':900},reduced_motion='reduce',accept_downloads=True);boot(p)
            # Import and end-result are not reset by selectors.
            record_data=dict(version=1,rules='mancala-basic-48',start=[0,0,0,0,0,1,1,0,0,0,0,0],initialTurn=0,human=0,moves=[6])
            p.locator('input[type=file]').set_input_files({'name':'fixture.json','mimeType':'application/json','buffer':json.dumps(record_data).encode()})
            expect(p.locator('.game-stage')).to_have_class(re.compile('victory'));before=snap(p);choices(p,1,3)
            assert snap(p)==before and record(p)['moves']==[6]
            expect(p.locator('.event-text')).to_have_text('あなたの勝ち')
            go(p,'practice');button(p,'練習用の盤面').click()
            button(p,'ヒントを表示').click();expect(p.locator('.actions .tag').first).to_be_visible()
            before=snap(p);p.get_by_label('演出の速さ').select_option('fast');assert snap(p)==before
            p.get_by_label('ヒント表示').select_option('always');assert snap(p)==before
            print('PASS completed match, practice settings preserve board',flush=True)
            go(p,'puzzles');expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id','L1-0001')
            p.locator('.board [data-slot="1"]').click()
            expect(p.locator('.puzzle-history span').first).to_contain_text('2番')
            # Wait for the automatic reply or terminal, not an arbitrary delay.
            p.wait_for_function("()=>document.querySelector('.puzzle-stage.finished')||document.querySelector('.puzzle-stage .board .pit:enabled')",timeout=20000)
            before=snap(p,history='.puzzle-history');verdict=p.locator('.puzzle-host .status').first.inner_text()
            p.get_by_label('難度').select_option('2')
            assert snap(p,history='.puzzle-history')==before and p.locator('.puzzle-host .status').first.inner_text()==verdict
            expect(p.get_by_label('難度')).to_have_value('2');expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id','L1-0001')
            button(p,'もう一度').click();expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id','L1-0001')
            expect(p.get_by_label('難度')).to_have_value('2')
            questions=json.loads((ROOT/'site/content/puzzles.json').read_text(encoding='utf-8'))['puzzles']
            next_id=next(q['id'] for q in questions if q['level']==2)
            button(p,'次の問題').click();expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id',next_id)
            expect(p.locator('.puzzle-history')).to_contain_text('まだ手を選んでいません')
            print('PASS puzzle difficulty stages only; retry same, next applies',flush=True)
            go(p,'research');button(p,'手順探索').click()
            expect(p.locator('.actions button').first).to_be_enabled()
            p.locator('.actions button').first.click();expect(p.get_by_text('深さ 1手',exact=False)).to_be_visible()
            old=ring(p.locator('.board'))
            p.get_by_label('探索の開始盤面').select_option('sample-tree')
            assert ring(p.locator('.board'))==old;expect(p.get_by_text('深さ 1手',exact=False)).to_be_visible()
            button(p,'選んだ盤面から探索').click();expect(p.get_by_text('深さ 0手（4手まで事前に用意）',exact=False)).to_be_visible()
            go(p,'results');first=p.locator('#result-first');opening=p.locator('#result-opening')
            first.get_by_role('button',name='3 → 5 先手 勝ち').click()
            opening.get_by_label('探索範囲').select_option('all');opening.get_by_role('button',name='範囲を切り替える').click()
            old=ring(opening.locator('.board'));path=opening.locator('.result-path').inner_text()
            opening.get_by_label('探索範囲').select_option('strategy')
            assert ring(opening.locator('.board'))==old and opening.locator('.result-path').inner_text()==path
            opening.get_by_role('button',name='範囲を切り替える').click()
            expect(opening.locator('.result-path')).to_contain_text('0手')
            traps=p.locator('#result-mistakes');traps.get_by_role('button',name='答えを見る').click()
            old=traps.locator('.status').inner_text();traps.get_by_label('例題').select_option('1');traps.get_by_label('例題').select_option('0')
            assert traps.locator('.status').inner_text()==old
            p.close();b.close();print('PASS research tree/range selection and example answer preservation',flush=True)
        assert not errors,errors
        assert all(x.startswith(url) or x.startswith(('about:','data:','blob:')) for x in requests),requests
        assert not any('kids' in x or x.endswith('/index.html') for x in requests),requests
        print('BROWSER PASS: 6 scenarios; no page errors or outside/child requests')
    finally:server.shutdown();server.server_close();worker.join()

if __name__=='__main__':run()
