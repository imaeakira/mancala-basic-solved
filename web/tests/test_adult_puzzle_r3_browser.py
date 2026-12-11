"""R3: actual browser continuation, exact local table, missing data and mobile goals.
--bridge is for sandboxes blocking local browser navigation (same source and real Range HTTP).
"""
import json, os, re, sys, threading, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from adult_test_wait import retry_geometry
from functools import partial
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
from test_adult_visual_browser import launch,freeze,advance,pending,thaw
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import sow,terminal
from webdata import Reader
OUT=ROOT/'evidence/adult_visual_r3'
BRIDGE='--bridge' in sys.argv
class Quiet(Handler):
    def log_message(self,*args):pass

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    url=f'http://127.0.0.1:{server.server_port}/'; errors=[]; requests=[]; http_requests=[]
    fixture=Reader(ROOT/'site/data'); questions=json.loads((ROOT/'site/content/puzzles.json').read_text(encoding='utf-8'))['puzzles']; q=questions[0]
    good=q['winning'][0];bad=next(a['hole'] for a in q['actions'] if a['value']==0)
    def boot(p,tab='puzzles'):
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:requests.append(r.url))
        if not BRIDGE:
            p.add_init_script('window.__failTable=false;const raw=window.fetch.bind(window);window.fetch=(path,opt)=>window.__failTable&&/\\.(idx|dat)$/.test(path)?Promise.reject(Error("test offline")):raw(path,opt)')
            p.goto(url+'adult.html#'+tab);return
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target;http_requests.append(target)
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/adult.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'site/style.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="app.mjs"></script>','')
        p.set_content(html);p.evaluate(r'''tab=>{location.hash=tab;window.__failTable=false;window.fetch=async(path,opt={})=>{if(window.__failTable&&/\.(idx|dat)$/.test(path))throw Error('test offline');const r=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}}''',tab)
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'))
        p.add_script_tag(content=code)
    def root(p):expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id',q['id']);expect(p.locator('.puzzle-history')).to_contain_text('まだ手を選んでいません');expect(p.locator('.board .pit:enabled').first).to_be_enabled()
    def snap(p):return p.locator('.board [data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')
    def board_expected(board,turn,goals):return list(board[:6])+[goals[turn]]+list(board[6:])+[goals[1-turn]]
    def read_line(p):return p.locator('.puzzle-history span').all_text_contents()
    def verify_line(p,expected_first=None):
        board=q['board'];turn=0;goals=[0,0]
        for i,row in enumerate(read_line(p)):
            match=re.match(r'\d+\. (あなた|相手) (\d+)番（(勝ち|負け|未確認)）',row);assert match,row
            who,number,value=match.groups();number=int(number);h=number if turn==0 else number-7;assert 1<=h<=6;assert who==('あなた' if turn==0 else '相手')
            acts=fixture.actions(board);a=next(a for a in acts if a['hole']==h);assert value==('勝ち' if a['value']==1 else '負け'),row
            if i==0 and expected_first is not None:assert h==expected_first
            if i>0 and turn==1:assert a['value']==max(x['value'] for x in acts)
            board,same,last,g=sow(board,h-1);goals[turn]+=g[0];goals[1-turn]+=g[1];turn=turn if same else 1-turn
        assert snap(p)==board_expected(board,turn,goals),(snap(p),board_expected(board,turn,goals));return board,turn,goals
    def ready(p,n=2):
        expect(p.locator('.puzzle-history span')).to_have_count(n,timeout=20000);expect(p.locator('.board.sowing')).to_have_count(0);expect(p.locator('.board .pit:enabled').first).to_be_enabled(timeout=20000)
    def choose(p,h):p.locator(f'.board [data-slot="{h-1}"]').click()
    def shot(p,name):
        p.locator('.game-stage').scroll_into_view_if_needed();p.screenshot(path=str(OUT/(name+'.png')),full_page=True,animations='disabled')
    @retry_geometry
    def layout(p):
        dims=p.locator('.board').evaluate('''b=>{const r=e=>{const x=e.getBoundingClientRect();return {l:x.left,r:x.right,t:x.top,b:x.bottom,w:x.width,h:x.height}};return {board:r(b),pits:[...b.querySelectorAll('.pit')].map(r),left:r(b.querySelector('.top-goal')),right:r(b.querySelector('.bottom-goal')),vw:innerWidth,scroll:document.documentElement.scrollWidth}}''')
        assert dims['scroll']<=dims['vw'],dims
        assert all(x['w']>=44 and x['h']>=44 for x in dims['pits']),dims
        assert dims['left']['r']<=min(x['l'] for x in dims['pits']) and dims['right']['l']>=max(x['r'] for x in dims['pits']),dims
        for goal in (dims['left'],dims['right']):
            assert goal['t']<=min(x['t'] for x in dims['pits']) and goal['b']>=max(x['b'] for x in dims['pits']),dims
        return {'width':dims['vw'],'min_hole_width':round(min(x['w'] for x in dims['pits']),2),'min_hole_height':round(min(x['h'] for x in dims['pits']),2),'goal_left':round(dims['left']['w'],2),'goal_right':round(dims['right']['w'],2),'overflow':dims['scroll']-dims['vw']}
    try:
        with sync_playwright() as pw:
            b=launch(pw); metrics=[]
            p=b.new_page(viewport={'width':1280,'height':900},reduced_motion='reduce');boot(p);root(p)
            # Both first choices are actually played, and the exact reply is made.
            for h,label,winner in [(good,'correct',0),(bad,'incorrect',1)]:
                p.get_by_role('button',name='もう一度').click();root(p);choose(p,h);ready(p);verify_line(p,h)
                expect(p.locator('.status')).to_contain_text('正解！' if h==good else '不正解')
                p.get_by_role('button',name='ヒントを表示').click();expect(p.locator('.actions .tag').first).to_be_visible();board,turn,_=verify_line(p,h)
                assert p.locator('.actions .tag').all_text_contents()==['勝ち' if a['value']==1 else '負け' for a in fixture.actions(board)]
                shot(p,'desktop_'+label)
                # A snapshot is restored exactly, even when the next side is the opponent.
                after=snap(p);history=read_line(p);p.get_by_role('button',name='1手戻る').click();expect(p.locator('.puzzle-history span')).to_have_count(1);verify_line(p,h)
                p.get_by_role('button',name='1手進む').click();ready(p);assert snap(p)==after and read_line(p)==history
                p.get_by_role('button',name='最後まで自動で進める').click();expect(p.locator('.puzzle-stage.finished')).to_be_visible(timeout=30000);board,turn,goals=verify_line(p,h);assert terminal(board) is not None and (turn if terminal(board)==1 else 1-turn)==winner
                expect(p.locator('.game-event')).to_have_text('あなたの勝ち' if winner==0 else '相手の勝ち');shot(p,'terminal_'+label)
                p.get_by_role('button',name='1手戻る').click();expect(p.locator('.puzzle-stage.finished')).to_have_count(0);p.get_by_role('button',name='1手進む').click();expect(p.locator('.puzzle-stage.finished')).to_have_count(1);verify_line(p,h)
            print('PASS correct/wrong, exact opponent, hints, both terminal results, undo/redo')
            # Branch after rewind; continue manually, then auto stop, no stale timer.
            p.get_by_role('button',name='もう一度').click();root(p);choose(p,good);ready(p)
            p.get_by_role('button',name='1手戻る').click();p.get_by_role('button',name='1手戻る').click();root(p);choose(p,bad);ready(p);verify_line(p,bad);p.get_by_role('button',name='ヒントを表示').click()
            board,turn,_=verify_line(p,bad);h=fixture.actions(board)[-1]['hole'];choose(p,h)
            expect(p.locator('.puzzle-history span').nth(2)).to_contain_text(f'{h if turn==0 else h+7}番');expect(p.locator('.puzzle-evaluation')).not_to_contain_text('読み込み中')
            p.get_by_role('button',name='最後まで自動で進める').click();p.get_by_role('button',name='自動を止める').click();expect(p.get_by_role('button',name='最後まで自動で進める')).to_be_visible();n=len(read_line(p));p.wait_for_timeout(450);assert len(read_line(p))==n
            p.get_by_role('button',name='次の問題').click();expect(p.locator('.puzzle-stage')).not_to_have_attribute('data-problem-id',q['id']);expect(p.locator('.puzzle-history')).to_contain_text('まだ手を選んでいません')
            print('PASS branch, manual play, auto pause and next problem')
            # A real in-flight animation can be skipped and reset, including navigation cancellation.
            a=b.new_page(viewport={'width':1280,'height':900});boot(a);root(a);freeze(a);choose(a,good);expect(a.locator('.board.sowing')).to_have_count(1);assert pending(a)==1;advance(a,0);advance(a,130);expect(a.locator('.hand-count')).to_have_attribute('data-remaining','1');a.get_by_role('button',name='演出を飛ばす').click();expect(a.locator('.puzzle-history span')).to_have_count(2);expect(a.locator('.board.sowing')).to_have_count(1);a.get_by_role('button',name='もう一度').click();root(a);assert advance(a,10000)==0;choose(a,good);expect(a.locator('.board.sowing')).to_have_count(1);a.locator('nav [data-tab=learn]').click();expect(a.locator('h1')).to_contain_text('ルール');assert advance(a,10000)==0;a.locator('nav [data-tab=puzzles]').click();expect(a.locator('.puzzle-history span')).to_have_count(1);expect(a.get_by_role('button',name='相手の応手を再開')).to_be_visible();a.get_by_role('button',name='相手の応手を再開').click();expect(a.locator('.board.sowing')).to_have_count(1);advance(a,0);advance(a,1801);ready(a);verify_line(a,good);thaw(a)
            print('PASS actual animation, skip, reset, navigation, resumed exact reply')
            # Root JSON works offline, but child-table failure must never launch a guess.
            o=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');boot(o);root(o);expect(o.locator('#coverage')).to_be_hidden();expect(o.locator('#coverage')).to_have_text('');o.evaluate('window.__failTable=true');choose(o,bad);expect(o.locator('.puzzle-unavailable')).to_be_visible(timeout=20000);expect(o.locator('.puzzle-evaluation')).to_contain_text('勝敗は未確認');expect(o.get_by_role('button',name='最後まで自動で進める')).to_be_disabled();expect(o.get_by_role('button',name='1手進む')).to_be_disabled();o.get_by_role('button',name='ヒントを表示').click();expect(o.locator('.actions .tag').first).to_have_text('未確認');assert len(read_line(o))==1;o.wait_for_timeout(450);assert len(read_line(o))==1;shot(o,'offline')
            o.evaluate('window.__failTable=false');o.get_by_role('button',name='表を再取得').click();ready(o);verify_line(o,bad)
            print('PASS missing table: no speculative loss/reply, retry recovers exact line')
            # Phones: actual touch targets and fixed left/right goals, including landscape.
            for name,w,h in [('phone390',390,844),('phone360',360,780),('phone349',349,780),('landscape',844,390),('narrow320',320,740)]:
                x=b.new_page(viewport={'width':w,'height':h},is_mobile=True,has_touch=True,reduced_motion='reduce');boot(x,'play');expect(x.locator('.board .pit:enabled').first).to_be_enabled();metrics.append(dict(viewport=name,**layout(x)));x.get_by_role('button',name='新規対局開始').tap();expect(x.locator('.game-event')).to_have_text('対局開始');bounds=x.locator('.board').bounding_box();assert bounds['y']>=0 and bounds['y']+bounds['height']<=h,(name,bounds);x.screenshot(path=str(OUT/(name+'_goals.png')),animations='disabled');x.locator('.board [data-slot="2"]').tap();expect(x.locator('.history span')).to_have_count(1);x.locator('nav [data-tab=puzzles]').tap();root(x);assert x.evaluate('scrollY')<=2;layout(x)
                if name=='phone390':
                    for k,label in [(good,'correct'),(bad,'incorrect')]:
                        x.get_by_role('button',name='もう一度').tap();root(x);x.locator(f'.board [data-slot="{k-1}"]').tap();ready(x);verify_line(x,k);x.get_by_role('button',name='ヒントを表示').tap();expect(x.locator('.actions .tag').first).to_be_visible();shot(x,'phone_'+label)
                x.close()
            (OUT/'layout_metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('PASS mobile goals, 44px hole targets, no overflow, start scroll, tab scroll:',metrics)
            assert all(r.startswith(url) or r.startswith(('about:','blob:','data:')) for r in requests),requests
            assert all('/data/' in r or '/content/' in r for r in http_requests),http_requests
            assert not any('kids' in r or r.endswith('/index.html') for r in requests+http_requests);assert not errors,errors
            b.close();print('BROWSER PASS: 6 scenarios; no child requests, off-site requests or page errors; '+('bridge' if BRIDGE else 'direct'))
    finally:server.shutdown();server.server_close();worker.join()
if __name__=='__main__':run()
