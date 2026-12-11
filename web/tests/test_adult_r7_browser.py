"""R7: victory effects and physical editor order. --chrome or --bridge as in R6.
The test controls animation clocks, not the game, and records Web Audio API calls.
"""
import json, re, sys, threading, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from adult_test_wait import retry_geometry
from functools import partial
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
from test_adult_visual_browser import launch, freeze, advance, thaw
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
OUT=ROOT/'evidence/adult_r7'
BRIDGE='--bridge' in sys.argv
START=[0,0,0,0,0,1,1,0,0,0,0,0]
class Quiet(Handler):
    def log_message(self,*args):pass

# Pause actual Web Animations at creation; no polling of a fleeting state.
# Stub the audio device to record its calls without assuming a speaker exists.
PROBE='''()=>{const native=Element.prototype.animate;
 window.__victoryProbe={animations:[],starts:0,clock:true,notes:[],stops:0};
 Element.prototype.animate=function(...args){const a=native.apply(this,args);if(this.matches('.victory-light,.victory-halo,.victory-sweep')){const p=window.__victoryProbe;p.animations.push(a);if(this.matches('.victory-light'))p.starts++;if(p.clock){a.pause();a.currentTime=0}}return a};
 class Param{setValueAtTime(v){this.value=v}exponentialRampToValueAtTime(v){this.value=v}}
 class Audio{constructor(){this.state='running';this.currentTime=1;this.destination={}}
 createGain(){return {gain:new Param(),connect(){},disconnect(){}}}
 createOscillator(){return {frequency:new Param(),connect(){},disconnect(){},start(){window.__victoryProbe.notes.push(this.frequency.value)},stop(t){if(t===undefined)window.__victoryProbe.stops++}}}}
 window.AudioContext=Audio;window.webkitAudioContext=Audio;}'''

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    url=f'http://127.0.0.1:{server.server_port}/';errors=[];requests=[];reports=[]
    def boot(p,tab='play'):
        p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda r:requests.append(r.url))
        if not BRIDGE:p.goto(url+'adult.html#'+tab)
        else:
            def http(path,headers):
                target=urllib.parse.urljoin(url,path);assert target.startswith(url),target;requests.append(target)
                try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
                except urllib.error.HTTPError as e:r=e
                with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
            p.expose_function('__http',http)
            html=(ROOT/'site/adult.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'site/style.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="app.mjs"></script>','')
            p.set_content(html);p.evaluate('''t=>{location.hash=t;window.fetch=async(path,opt={})=>{const r=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}}''',tab)
            code='\n'.join(re.sub(r'^import .*?;\s*$','',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'))
            p.add_script_tag(content=code)
        expect(p.locator(f'nav [data-tab={tab}]')).to_have_attribute('aria-current','page');p.evaluate(PROBE)
    def import_board(p,human=0,turn=0,moves=()):
        record=dict(version=1,rules='mancala-basic-48',start=START,initialTurn=turn,human=human,moves=list(moves))
        p.locator('#page input[type=file]').set_input_files({'name':'r7.json','mimeType':'application/json','buffer':json.dumps(record).encode()});expect(p.locator('.status')).to_contain_text('読み込みました')
    def starts(p):return p.evaluate('window.__victoryProbe.starts')
    def notes(p):return p.evaluate('window.__victoryProbe.notes.filter(f=>[523.25,659.25,783.99].includes(f))')
    def finish_move(p):
        expect(p.locator('.board.sowing')).to_have_count(1);advance(p,0);assert advance(p,5000)==0
        expect(p.locator('.game-stage.finished')).to_have_count(1)
    def win(p,animated=True):
        p.locator('.board [data-slot="5"]').click()
        if animated:finish_move(p)
        expect(p.locator('.game-stage.victory')).to_be_visible();expect(p.locator('.game-event')).to_have_text('あなたの勝ち')
        assert p.locator('.board [data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')==[0]*6+[1,1,0,0,0,0,0,0]
    def show_middle(p):
        expect(p.locator('.victory-light')).to_have_count(1)
        r=p.evaluate('''()=>{const a=window.__victoryProbe.animations.slice(-3);a.forEach(x=>x.currentTime=x.effect.getTiming().duration*.42);return {duration:a[0].effect.getTiming().duration,number:a.length,pointer:getComputedStyle(document.querySelector('.victory-light')).pointerEvents}}''')
        assert r['number']==3 and r['pointer']=='none',r
        p.wait_for_function("Number(getComputedStyle(document.querySelector('.victory-light')).opacity)>.6");return r
    def end_light(p):
        p.evaluate('window.__victoryProbe.animations.slice(-3).forEach(x=>x.finish())');expect(p.locator('.victory-light')).to_have_count(0);expect(p.locator('.game-event')).to_have_text('あなたの勝ち')
    @retry_geometry
    def order(p,expected):
        # Compare actual browser coordinates, not element order or only labels.
        r=p.evaluate('''()=>{const row=els=>[...els].sort((a,b)=>a.getBoundingClientRect().left-b.getBoundingClientRect().left);
          const pit=side=>row(document.querySelectorAll('.board .pit[data-player="'+side+'"]')).map(x=>[+x.dataset.number,+x.dataset.count,x.getBoundingClientRect().top]);
          const inputs=side=>row(document.querySelectorAll('.board-editor .edit-'+side+' input')).map(x=>[+x.dataset.boardNumber,+x.value,x.getBoundingClientRect().top]);
          return {top:pit(1),bottom:pit(0),editTop:inputs('top'),editBottom:inputs('bottom'),noOverflow:document.documentElement.scrollWidth<=innerWidth}}''')
        assert r['noOverflow'] and r['top'][0][2]<r['bottom'][0][2] and r['editTop'][0][2]<r['editBottom'][0][2],r
        for k,ek,inds in [('top','editTop',list(range(11,5,-1))),('bottom','editBottom',list(range(6)))]:
            assert [x[0] for x in r[k]]==[i+1 if i<6 else i+2 for i in inds] and [x[0] for x in r[ek]]==[i+1 if i<6 else i+2 for i in inds],r
            assert [x[1] for x in r[k]]==[expected[i] for i in inds]==[x[1] for x in r[ek]],r
        return r
    try:
        with sync_playwright() as pw:
            b=launch(pw)
            for name,w,h,touch in [('pc',1366,657,False),('phone',390,844,True)]:
                p=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=touch,has_touch=touch);boot(p);freeze(p);import_board(p,human=int(touch),turn=int(touch));win(p)
                assert starts(p)==1 and notes(p)==[523.25,659.25,783.99],(starts(p),notes(p));reports.append(dict(name=name,**show_middle(p)))
                p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(OUT/(name+'_victory_during.png')));end_light(p);p.screenshot(path=str(OUT/(name+'_victory_after.png')))
                expect(p.get_by_role('button',name='新規対局開始')).to_be_enabled();p.locator('nav [data-tab=learn]').click();expect(p.locator('h1')).to_contain_text('ルール');p.locator('nav [data-tab=play]').click();expect(p.locator('.game-stage.victory')).to_be_visible();assert starts(p)==1 and p.locator('.victory-light').count()==0
                p.get_by_role('button',name='待った').click();expect(p.locator('.game-stage.finished')).to_have_count(0);win(p);assert starts(p)==2
                p.get_by_role('button',name='新規対局開始').click();expect(p.locator('.victory-light')).to_have_count(0);expect(p.locator('.game-stage.finished')).to_have_count(0);thaw(p);p.close();print(f'PASS {name}: win, one-shot light, chord, undo, new game',flush=True)
            p=b.new_page(viewport={'width':1366,'height':657});boot(p);freeze(p)
            p.get_by_role('button',name='音：オン').click();import_board(p);win(p);show_middle(p);assert not notes(p)
            p.get_by_label('演出の速さ').select_option('instant');expect(p.locator('.victory-light')).to_have_count(0);p.get_by_role('button',name='音：オフ').click();import_board(p);win(p,False);assert starts(p)==1 and not notes(p)
            p.get_by_label('演出の速さ').select_option('fast');import_board(p);win(p);assert show_middle(p)['duration']==700
            stops=p.evaluate('window.__victoryProbe.stops');p.get_by_role('button',name='音：オン').click();assert p.evaluate('window.__victoryProbe.stops')>=stops+3
            p.emulate_media(reduced_motion='reduce');expect(p.locator('.victory-light')).to_have_count(0);import_board(p);win(p,False);assert starts(p)==2
            p.emulate_media(reduced_motion='no-preference');import_board(p,moves=[6]);expect(p.locator('.game-stage.victory')).to_be_visible();assert starts(p)==2
            import_board(p,human=0,turn=1);finish_move(p);expect(p.locator('.game-stage.defeat')).to_be_visible();expect(p.locator('.game-event')).to_have_text('相手の勝ち');assert starts(p)==2
            p.evaluate('window.__victoryProbe.clock=false');import_board(p);win(p);assert starts(p)==3;expect(p.locator('.victory-light')).to_have_count(0,timeout=5000);expect(p.locator('.game-event')).to_have_text('あなたの勝ち');thaw(p);p.close();print('PASS preferences, cancellation, imported win, loss, real animation completion',flush=True)
            p=b.new_page(viewport={'width':1366,'height':657});boot(p,'practice');freeze(p);import_board(p);win(p);assert starts(p)==1;end_light(p);thaw(p);p.close();print('PASS practice victory',flush=True)
            # Let normal sowing finish natively here: the exact reply may start
            # between checks. Only the victory effect is paused by the probe.
            p=b.new_page(viewport={'width':1366,'height':657});boot(p,'puzzles')
            q=json.loads((ROOT/'site/content/puzzles.json').read_text(encoding='utf-8'))['puzzles'][0]
            p.locator('.puzzle-tools > summary').click();p.get_by_label('演出の速さ').select_option('fast')
            p.locator(f'.board [data-slot="{q["winning"][0]-1}"]').click()
            p.get_by_role('button',name='最後まで自動で進める').click(timeout=20000)
            expect(p.locator('.puzzle-stage.victory')).to_be_visible(timeout=30000);assert starts(p)==1;end_light(p)
            p.get_by_role('button',name='1手戻る').click();expect(p.locator('.puzzle-stage.finished')).to_have_count(0)
            p.get_by_role('button',name='1手進む').click();expect(p.locator('.puzzle-stage.victory')).to_be_visible();assert starts(p)==1 and p.locator('.victory-light').count()==0;p.close();print('PASS puzzle victory and replay',flush=True)
            for name,w,h,touch in [('pc',1366,657,False),('phone',390,844,True)]:
                p=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=touch,has_touch=touch);boot(p,'research');expect(p.locator('.board-editor input')).to_have_count(12);order(p,[4]*12)
                a=[1,2,3,4,5,6];opp=[0,1,2,3,4,5]
                for side,values in [('top',opp[::-1]),('bottom',a)]:
                    for field,v in zip(p.locator('.edit-'+side+' input').all(),values):field.fill(str(v))
                p.get_by_role('button',name='この盤面を調べる').click();expect(p.get_by_text('編集した局面です。')).to_be_visible();order(p,a+opp)
                p.get_by_role('button',name='手番を交換').click();order(p,a+opp);p.get_by_role('button',name='手番を交換').click();order(p,a+opp)
                p.get_by_label('相手の穴13番',exact=True).fill('49');p.get_by_role('button',name='この盤面を調べる').click();expect(p.get_by_text('合計48以下にしてください')).to_be_visible();p.get_by_label('相手の穴13番',exact=True).fill('5');p.get_by_role('button',name='この盤面を調べる').click();order(p,a+opp)
                p.evaluate('window.scrollTo(0,0)');p.screenshot(path=str(OUT/(name+'_editor_full.png')),full_page=True);p.locator('.board-editor').scroll_into_view_if_needed();p.screenshot(path=str(OUT/(name+'_editor_view.png')));p.close();print(f'PASS {name}: physical editor order, 12 values, swap, validation, no overflow',flush=True)
            assert not errors,errors;assert all(x.startswith(url) or x.startswith(('about:','data:','blob:')) for x in requests),requests;assert not any('kids' in x or x.endswith('/index.html') for x in requests),requests;b.close()
        (OUT/'victory_metrics.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('BROWSER PASS: 7 groups; no page errors, offsite or child requests',flush=True)
    finally:server.shutdown();server.server_close();worker.join()
if __name__=='__main__':run()
