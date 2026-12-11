"""Adult visual R2: Chromium real DOM and user operations. --bridge for URL policy environments.
Direct mode uses the exact site over a local Range server; bridge mode injects the same source
files, forwards fetch to that server, and does not claim to test the browser module loader.
"""
import json, os, re, shutil, sys, threading, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from adult_test_wait import retry_geometry
from functools import partial
from http.server import ThreadingHTTPServer
from statistics import median
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import sow,terminal,INITIAL
OUT=ROOT/'evidence/adult_visual_r2'; OUT.mkdir(parents=True,exist_ok=True)
BRIDGE='--bridge' in sys.argv

def launch(pw):
    channel=os.environ.get('CHROMIUM_CHANNEL') or ('chrome' if '--chrome' in sys.argv else None)
    if channel:return pw.chromium.launch(channel=channel,headless=True)
    executable=os.environ.get('CHROMIUM') or shutil.which('chromium') or shutil.which('chromium-browser')
    return pw.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox'])

# Test-only frame driver. It controls the main-world animation callbacks, not browser
# layout, Playwright's actionability checks, or the opponent's real async work.
# A screenshot/slow assertion cannot consume a transient application state.
def freeze(p):
    p.evaluate('''() => {
      const nativeRAF=window.requestAnimationFrame.bind(window), nativeCancel=window.cancelAnimationFrame.bind(window);
      let now=0, id=0;const queued=new Map();
      window.requestAnimationFrame=cb=>{queued.set(++id,cb);return id};
      window.cancelAnimationFrame=i=>queued.delete(i);
      window.__motionClock={advance:ms=>{now+=ms;const batch=[...queued.keys()];for(const i of batch){const cb=queued.get(i);if(cb){queued.delete(i);cb(now)}}return queued.size},
        pending:()=>queued.size,restore:()=>{if(queued.size)throw Error('pending animation');window.requestAnimationFrame=nativeRAF;window.cancelAnimationFrame=nativeCancel;delete window.__motionClock}};
    }''')

def advance(p,ms):return p.evaluate('ms=>window.__motionClock.advance(ms)',ms)
def pending(p):return p.evaluate('window.__motionClock.pending()')
def thaw(p):p.evaluate('window.__motionClock.restore()')
class Quiet(Handler):
    def log_message(self,*args):pass

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{server.server_port}/';errors=[];requests=[];http_requests=[]
    def boot(p):
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:requests.append(r.url))
        if not BRIDGE:
            p.goto(url+'adult.html#play');return
        def http(path,headers):
            assert isinstance(path,str) and path,repr(path)
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target;http_requests.append(target)
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/adult.html').read_text(encoding="utf-8").replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'site/style.css').read_text(encoding="utf-8")+'</style>').replace('<script type="module" src="app.mjs"></script>','')
        p.set_content(html);p.evaluate("() => {location.hash='play';window.fetch=async(path,opt={})=>{if(typeof path!=='string'||!path)throw Error('invalid fetch path');const r=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})};}")
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding="utf-8"),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'))
        p.add_script_tag(content=code)
    def shot(p,name,stage=False):
        target=str(OUT/(name+'.png'))
        if stage:
            # Capture the page at the stage's location, without waiting for a live
            # animation's replaceable element handle to become stable.
            box=p.locator('.game-stage').bounding_box();p.screenshot(path=target,clip=box,animations='disabled')
        else:p.screenshot(path=target,full_page=True,animations='disabled')
    def ring(p):return p.locator('.board [data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')
    def expected(p,goals,turn):return list(p[:6])+[goals[turn]]+list(p[6:])+[goals[1-turn]]
    def import_board(p,start,human=0,turn=0,moves=()):
        record=dict(version=1,rules='mancala-basic-48',start=list(start),initialTurn=turn,human=human,moves=list(moves))
        p.locator('#page input[type=file]').set_input_files({'name':'fixture.json','mimeType':'application/json','buffer':json.dumps(record).encode()})
        expect(p.locator('.status')).to_contain_text('読み込みました')
    def ready(p):expect(p.locator('.board .pit:enabled').first).to_be_enabled(timeout=20000)
    def finished_move(p):expect(p.locator('.board.sowing')).to_have_count(0,timeout=20000)
    def mark(p):return [int(x) for x in p.locator('.board .mark').evaluate_all('xs=>xs.map(x=>x.dataset.slot)')]
    @retry_geometry
    def layout(p):
        assert p.evaluate('document.documentElement.scrollWidth <= innerWidth'),p.viewport_size
        assert p.locator('.board .pit').evaluate_all('xs=>xs.every(x=>x.getBoundingClientRect().width>=44 && x.getBoundingClientRect().height>=44)'),(p.viewport_size,p.locator('.board .pit').first.bounding_box())
    try:
        with sync_playwright() as pw:
            b=launch(pw)
            pages=[]
            for name,w,h,touch in [('desktop',1280,900,False),('tablet',768,1024,True),('phone',390,844,True),('small',320,740,True)]:
                p=b.new_page(viewport={'width':w,'height':h},is_mobile=touch,has_touch=touch,device_scale_factor=1,accept_downloads=True)
                pages.append(p);boot(p);expect(p.locator('#coverage')).to_be_hidden();expect(p.locator('#coverage')).to_have_text('');ready(p);layout(p)
                assert ring(p)==expected(INITIAL,[0,0],0)
                assert p.locator('.board .pebble').count()==48
                if name!='small':shot(p,name+'_play')
                if name=='desktop':desktop=p
                if name=='phone':phone=p
            print('PASS 320/390/768/1280 viewport, physical stones and >=44px hole targets')
            p=desktop;p.bring_to_front();freeze(p);p.get_by_label('演出の速さ').select_option('slow')
            # Controlled frames verify real DOM, not just a duplicated projection.
            # The clock is held across each assertion, screenshot and user action.
            h=2;p.locator(f'.board [data-slot="{h}"]').click();expect(p.locator('.board.sowing')).to_have_count(1)
            assert pending(p)==1;advance(p,0);advance(p,170)
            hand=p.locator('.hand-count');expect(hand).to_have_attribute('data-remaining','4')
            work=expected(INITIAL,[0,0],0);work[h]=0;assert ring(p)==work;shot(p,'sow_01_lifted',True)
            advance(p,195);expect(p.locator('.flying-stone.visible')).to_have_count(1);shot(p,'sow_02_flight',True)
            for i,slot in enumerate([3,4,5,6],1):
                advance(p,195 if i==1 else 390);expect(hand).to_have_attribute('data-remaining',str(4-i));work[slot]+=1;assert ring(p)==work,(i,ring(p),work)
                if i in (1,2,4):shot(p,f'sow_0{i+2}_drop_{i}',True)
            assert mark(p)==[6];advance(p,249);expect(hand).to_have_attribute('data-remaining','0');assert advance(p,1)==0
            finished_move(p);ready(p);assert ring(p)==work and mark(p)==[6];expect(p.locator('.game-event')).to_contain_text('もう一度自分の番');shot(p,'sow_07_again',True)
            print('PASS actual animated drops, each displayed ring, final own-goal mark and extra turn; controlled clock')
            # Keyboard skip during a flight; exact once and focus restoration.
            p.get_by_role('button',name='新規対局開始').click();p.locator('.board [data-slot="2"]').click();advance(p,0);advance(p,285);expect(p.locator('.flying-stone.visible')).to_have_count(1)
            skip=p.get_by_role('button',name='演出を飛ばす');skip.focus();skip.press('Enter');finished_move(p);assert ring(p)==work;assert p.locator('.history span').count()==1
            assert p.locator('.board .pit:focus').count()==1;assert advance(p,10000)==0
            p.get_by_role('button',name='待った').click();assert ring(p)==expected(INITIAL,[0,0],0)
            print('PASS keyboard skip, one commit, focus restored and undo')
            # Reset/undo/nav cancel pending animation; deliberately advance a stale clock.
            for label in ['新規対局開始','待った']:
                p.locator('.board [data-slot="2"]').click();advance(p,0);advance(p,200);expect(p.locator('.board.sowing')).to_have_count(1);p.get_by_role('button',name=label).click();assert advance(p,10000)==0;assert ring(p)==expected(INITIAL,[0,0],0);assert p.locator('.history span').count()==0
            p.locator('.board [data-slot="2"]').click();advance(p,0);advance(p,200);expect(p.locator('.board.sowing')).to_have_count(1);p.locator('nav [data-tab=learn]').click();expect(p.locator('h1')).to_contain_text('ルール');assert advance(p,10000)==0;p.locator('nav [data-tab=play]').click();expect(p.locator('h1')).to_have_text('対局');ready(p);assert ring(p)==work and p.locator('.history span').count()==1
            p.get_by_role('button',name='待った').click();assert ring(p)==expected(INITIAL,[0,0],0)
            print('PASS reset/undo/navigation during animation, no stale visual writes')
            # Both seats; opponent goal and terminal priority, both result seals.
            p.get_by_label('演出の速さ').select_option('fast');start=(1,0,0,0,0,8,1,0,0,0,0,0);import_board(p,start,human=1,turn=1)
            p.locator('.board [data-slot="5"]').click();advance(p,0);assert advance(p,900)==0;finished_move(p);ready(p);child,same,last,g=sow(start,5);assert same and last==13;assert ring(p)==expected(child,[g[1],g[0]],1);assert mark(p)==[13];expect(p.locator('.game-event')).to_contain_text('もう一度自分の番')
            start=(0,0,0,0,0,1,1,0,0,0,0,0);import_board(p,start,human=1,turn=1);p.locator('.board [data-slot="5"]').click();advance(p,0);assert advance(p,900)==0;finished_move(p);expect(p.locator('.game-stage.victory')).to_be_visible();expect(p.locator('.game-event')).to_have_text('あなたの勝ち');expect(p.locator('.result-emblem')).to_be_visible();assert mark(p)==[6];shot(p,'terminal_win',True)
            import_board(p,start,human=0,turn=1);expect(p.locator('.board.sowing')).to_have_count(1,timeout=20000);advance(p,0);assert advance(p,900)==0;expect(p.locator('.game-stage.defeat')).to_be_visible();expect(p.locator('.game-event')).to_have_text('相手の勝ち');expect(p.locator('.result-emblem')).to_be_visible();assert mark(p)==[6];shot(p,'terminal_loss',True)
            print('PASS second seat, opponent-goal extra turn, terminal priority and win/loss seals')
            # A long frame catches up to the correct projection; the normal budget
            # includes final hold, and a very delayed final frame cannot extend it.
            p.get_by_label('演出の速さ').select_option('normal');start=(0,47,0,0,0,0,1,0,0,0,0,0);import_board(p,start)
            p.locator('.board [data-slot="1"]').click();advance(p,0);advance(p,130+1490*20/47+1)
            partial_ring=expected(start,[0,0],0);partial_ring[1]=0
            for i in range(1,21):partial_ring[(1+i)%14]+=1
            assert ring(p)==partial_ring;expect(p.locator('.hand-count')).to_have_attribute('data-remaining','27')
            advance(p,1490*27/47);child,same,last,g=sow(start,1);assert ring(p)==expected(child,list(g),0);expect(p.locator('.hand-count')).to_have_attribute('data-remaining','0');assert mark(p)==[6]
            # now at 1621 ms; the hold ends at 1800 ms. Use a margin at final tick.
            advance(p,178);expect(p.locator('.board.sowing')).to_have_count(1);assert advance(p,2)==0;ready(p);assert ring(p)==expected(child,list(g),0);assert mark(p)==[6]
            import_board(p,start);p.locator('.board [data-slot="1"]').click();advance(p,0);assert advance(p,10000)==0;ready(p);assert ring(p)==expected(child,list(g),0);assert p.locator('.history span').count()==1;thaw(p)
            print('PASS 47-stone absolute budget, dropped-frame catch-up and delayed completion')
            # In instant/reduced-motion modes no animation blocks a complete deterministic game.
            r=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce');boot(r);r.bring_to_front();r.evaluate('Math.random=()=>0');ready(r);freeze(r)
            assert r.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
            board=INITIAL;turn=0;goals=[0,0];moves=0
            while terminal(board) is None:
                ready(r);assert turn==0 and ring(r)==expected(board,goals,turn)
                h=next(i for i in range(6) if board[i]);r.locator(f'.board [data-slot="{h}"]').tap();assert r.locator('.board.sowing').count()==0 and pending(r)==0
                while True:
                    board,same,last,delta=sow(board,h);goals[turn]+=delta[0];goals[1-turn]+=delta[1];turn=turn if same else 1-turn;moves+=1
                    if terminal(board) is not None or turn==0:break
                    h=next(i for i in range(6) if board[i])
                if moves>250:raise AssertionError('too many turns')
            expect(r.locator('.game-stage.finished')).to_be_visible(timeout=20000);assert ring(r)==expected(board,goals,turn);winner=turn if terminal(board)==1 else 1-turn;expect(r.locator('.game-event')).to_have_text('あなたの勝ち' if winner==0 else '相手の勝ち');assert r.locator('.history span').count()==moves and pending(r)==0;thaw(r)
            print(f'PASS reduced-motion full 48-stone game: {moves} moves, exact physical board and winner={winner}')
            # Explicit speed setting switches a currently running visual to immediate completion.
            p=phone;p.bring_to_front();freeze(p);p.get_by_label('演出の速さ').select_option('slow');p.locator('.board [data-slot="2"]').tap();advance(p,0);advance(p,560);expect(p.locator('.hand-count')).to_have_attribute('data-remaining','3');before=ring(p)
            p.get_by_label('演出の速さ').select_option('fast');advance(p,0);assert ring(p)==before;expect(p.locator('.hand-count')).to_have_attribute('data-remaining','3');advance(p,101);expect(p.locator('.hand-count')).to_have_attribute('data-remaining','2')
            p.get_by_label('演出の速さ').select_option('instant');finished_move(p);assert ring(p)==work and pending(p)==0;thaw(p)
            p.get_by_role('button',name='音：オン').click();expect(p.get_by_role('button',name='音：オフ')).to_have_attribute('aria-pressed','false');p.get_by_role('button',name='音：オフ').click();expect(p.get_by_role('button',name='音：オン')).to_have_attribute('aria-pressed','true')
            print('PASS touch, speed change mid-move, mute control')
            # All data fetches must be from configured local table or generated study content in this fixture.
            p.get_by_role('button',name='途中盤面から開始').click();p.get_by_role('button',name='ヒントを表示').click();expect(p.locator('.actions .tag').first).not_to_have_text('未確認');shot(p,'phone_hint')
            p.locator('nav [data-tab=research]').click();p.get_by_role('button',name='練習用の盤面').click();expect(p.locator('.actions .tag').first).not_to_have_text('未確認');layout(p);shot(p,'phone_research')
            assert all(x.startswith(url) or x.startswith(('data:','blob:','about:')) for x in requests),requests
            assert all('/data/' in x or '/content/' in x for x in http_requests),http_requests
            assert not any('kids' in x or x.endswith('/index.html') for x in requests+http_requests)
            print(f'PASS no off-site/child requests: {len(requests)} native, {len(http_requests)} bridged HTTP')
            # Browser-side frame intervals, separate from screenshots. 47-stone move wraps several times.
            p=desktop;p.bring_to_front();p.locator('nav [data-tab=play]').click();p.get_by_label('演出の速さ').select_option('normal');import_board(p,(0,47,0,0,0,0,1,0,0,0,0,0));p.get_by_role('button',name='音：オン').click()
            cdp=p.context.new_cdp_session(p);cdp.send('Emulation.setCPUThrottlingRate',{'rate':4})
            try:
                p.evaluate('''()=>{window.__perf={ts:[],nodes:0,start:null,end:null};const perf=window.__perf;
                  const watch=new MutationObserver(()=>{const active=!!document.querySelector('.board.sowing');if(active&&perf.start===null){perf.start=performance.now();requestAnimationFrame(frame)}else if(!active&&perf.start!==null&&perf.end===null){perf.end=performance.now();watch.disconnect()}});
                  function frame(t){if(perf.end!==null)return;perf.ts.push(t);perf.nodes=Math.max(perf.nodes,document.querySelectorAll('.board *').length);requestAnimationFrame(frame)}
                  watch.observe(document.querySelector('#page'),{childList:true,subtree:true,attributes:true,attributeFilter:['class']});}''')
                p.locator('.board [data-slot="1"]').click();p.wait_for_function('window.__perf.end!==null',timeout=30000);ready(p);perf=p.evaluate('window.__perf')
            finally:cdp.send('Emulation.setCPUThrottlingRate',{'rate':1})
            child,same,last,g=sow((0,47,0,0,0,0,1,0,0,0,0,0),1);assert same and ring(p)==expected(child,list(g),0) and mark(p)==[6]
            ds=sorted(b-a for a,b in zip(perf['ts'],perf['ts'][1:]));assert perf['end']>=perf['start']
            # Timing metrics are observations, not environment-dependent pass criteria.
            result=dict(cpu_throttle=4,viewport=p.viewport_size,raf_intervals=len(ds),median_ms=round(median(ds),2) if ds else None,p95_ms=round(ds[int(.95*(len(ds)-1))],2) if ds else None,max_ms=round(max(ds),2) if ds else None,elapsed_ms=round(perf['end']-perf['start'],1),max_board_descendants=perf['nodes'])
            (OUT/'performance.json').write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8');print('PASS 47-stone animation under 4x CPU throttle:',result)
            assert all(x.startswith(url) or x.startswith(('data:','blob:','about:')) for x in requests),requests
            assert all('/data/' in x or '/content/' in x for x in http_requests),http_requests
            assert not any('kids' in x or x.endswith('/index.html') for x in requests+http_requests)
            assert not errors,errors;b.close();print('BROWSER PASS: 10 scenarios, no page errors; mode='+('bridge' if BRIDGE else 'direct'))
    finally:server.shutdown();server.server_close();thread.join()
if __name__=='__main__':run()
