"""R6 layout / quick start / mid-sow speed / automatic recap.
Use native Chromium normally; --bridge is the same restricted-host adapter as R5.
"""
from kids_visual_support import eventually_visual, visual_check
import os, re, shutil, sys, threading, urllib.request, urllib.error, urllib.parse
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import sow,terminal
class Quiet(Handler):
    def log_message(self,*args):pass

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/';bridge='--bridge' in sys.argv;errors=[]
    def boot(p):
        p.on('pageerror',lambda e:errors.append(str(e)))
        # Seed before module loads for reproducible rule / recap paths; new policy
        # is independently exercised without this deterministic branch.
        if not bridge:
            p.add_init_script('Math.random=()=>0');p.goto(url);return
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
        p.set_content(html);p.evaluate('''()=>{const m=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''')
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs'));p.add_script_tag(content=code)
    def ring(p):return [int(p.locator(f'.kid-pit[data-slot="{i}"] .count').text_content()) for i in range(14)]
    def quick(p):p.get_by_role('button',name='すぐ あそぶ！',exact=False).click();expect(p.locator('.kid-pit.playable')).to_have_count(6)
    def custom(p,n=2,side='first',level=0):
        p.locator('#home-link').click();p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();p.locator(f'[data-size="{n}"]').click();p.locator(f'[data-opponent="{level}"]').click();p.locator(f'[data-start-side="{side}"]').click();p.get_by_role('button',name='はじめる！').click()
    def shot(p,name):p.screenshot(path=str(ROOT/'evidence'/f'r6_{name}.png'),animations='disabled')
    @eventually_visual
    def in_view(p):
        assert p.evaluate('scrollY===0'),p.evaluate('scrollY')
        rect=p.locator('.kid-board').bounding_box();assert rect['y']>=0 and rect['y']+rect['height']<=p.viewport_size['height']+1,rect
        sizes=p.locator('.kid-pit:not(.goal)').evaluate_all('xs=>xs.map(x=>[x.getBoundingClientRect().width,x.getBoundingClientRect().height])');assert all(w>=44 and h>=44 for w,h in sizes),(p.viewport_size,sizes,p.locator('.kid-board').bounding_box())
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    try:
      with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        for w,h,name in [(390,844,'phone'),(320,640,'small_phone'),(844,390,'landscape'),(820,1180,'tablet'),(1280,900,'desktop')]:
            p=b.new_page(viewport={'width':w,'height':h},has_touch=True,reduced_motion='reduce');boot(p)
            q=p.get_by_role('button',name='すぐ あそぶ！',exact=False)
            def home_target():
                r=q.bounding_box();assert r and (r['y']+r['height']<=h or name=='landscape'),r
            visual_check(p,home_target)
            if name=='phone':shot(p,'phone_home')
            quick(p);assert ring(p)==[1]*6+[0]+[1]*6+[0];in_view(p)
            if name in ('phone','landscape','tablet','desktop'):shot(p,name+'_quick_game')
            # Starting by scrolling the full settings screen must not hide the board.
            p.locator('#home-link').click();p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();p.get_by_role('button',name='はじめる！').scroll_into_view_if_needed();p.get_by_role('button',name='はじめる！').click();expect(p.locator('.kid-pit.playable')).to_have_count(6);in_view(p)
            assert p.locator('.pit-number').all_text_contents()==[str(i) for i in range(1,15)]
            p.locator('[data-slot="7"]').tap();expect(p.locator('.game-message')).to_contain_text('じぶんの ばんの あな');assert ring(p)==[1]*6+[0]+[1]*6+[0]
            p.close()
        print('PASS one-click quick start, setup scroll reset, visible board and >=44px targets at 320/390/844 landscape/820/1280, numbered holes, wrong-side feedback')
        # 4 stones from hole 3 ends in own goal, so no bot is scheduled.
        p=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='no-preference');boot(p);custom(p,4);p.locator('[data-speed="slow"]').click()
        # Hold only the sow delays, not Playwright or other application timers.
        # This detects the old captured delay even on a busy test machine.
        p.evaluate('''()=>{const original=window.setTimeout.bind(window),q=[];window.setTimeout=(cb,ms,...args)=>{if(ms===390||ms===100||ms===195){q.push({cb:()=>cb(...args),ms});return -q.length}return original(cb,ms,...args)};window.__sowClock={delays:()=>q.map(x=>x.ms),step:()=>{q.shift()?.cb()},restore:()=>{if(q.length)throw Error('pending sow');window.setTimeout=original}}}''')
        p.locator('[data-slot="2"]').tap();expect(p.locator('.flying')).to_be_visible();assert p.evaluate('window.__sowClock.delays()')==[390]
        p.locator('[data-speed="fast"]').click();p.evaluate('window.__sowClock.step()');assert p.evaluate('window.__sowClock.delays()')==[100]
        p.locator('[data-speed="instant"]').click();p.evaluate('window.__sowClock.step()');assert p.evaluate('window.__sowClock.delays()')==[];expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=1500);p.evaluate('window.__sowClock.restore()')
        board,same,_,goals=sow((4,)*12,2);assert same and ring(p)==list(board[:6])+[goals[0]]+list(board[6:])+[goals[1]]
        assert p.locator('[data-slot="3"] .marble').count()==5
        p.locator('[data-slot="2"]').tap();expect(p.locator('.game-message')).to_contain_text('ここは 0こ');assert ring(p)==list(board[:6])+[goals[0]]+list(board[6:])+[goals[1]];shot(p,'five_stones')
        print('PASS speed change mid-move, exact final ring, five visible stones and empty-hole feedback')
        # Real losing match (rightmost human move, fixed random branch for old path).
        p.emulate_media(reduced_motion='reduce');custom(p,2);p.locator('[data-speed="instant"]').click();base=int(p.locator('#stars').text_content().split()[-1]);board=(2,)*12;turn=0
        for _ in range(100):
            if terminal(board) is not None:break
            expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=12000);h=max(i for i in range(6) if board[i]);p.locator(f'[data-slot="{h}"]').tap()
            while True:
                board,same,_,_=sow(board,h);turn=turn if same else 1-turn
                if terminal(board) is not None or turn==0:break
                h=next(i for i in range(6) if board[i])
        else:raise AssertionError('not terminal')
        expect(p.locator('.game-message')).to_contain_text('まめの かち');assert int(p.locator('#stars').text_content().split()[-1])==base;expect(p.locator('.round-tip')).to_be_visible();assert p.locator('.round-tip h2').count()==1;shot(p,'loss_tip');print('PASS explicit actual winner, no star for loss, automatic single recap')
        # Confirm the known 24-stone bad opening is automatically shown on a completed game.
        custom(p,2);p.locator('[data-speed="instant"]').click()
        for _ in range(100):
            if p.get_by_role('button',name='もういっかい！').count():break
            expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=12000);p.locator('.kid-pit.playable').first.tap()
        else:raise AssertionError('not terminal')
        expect(p.locator('.game-message')).to_contain_text('きみの かち');expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);expect(p.locator('.round-tip')).to_be_hidden();expect(p.get_by_role('button',name='ここから やってみる！',exact=True)).to_have_count(0);shot(p,'winning_tip');p.get_by_role('button',name='ふりかえり',exact=True).click();expect(p.locator('.review-copy')).to_contain_text('あいてが かてる てを つづけると');expect(p.locator('[data-slot="5"]')).to_have_class(re.compile(r'\bmarked\b'));expect(p.locator('[data-slot="0"]')).to_have_class(re.compile(r'\blast\b'));p.get_by_role('button',name='ここから やってみる！',exact=True).click();assert ring(p)==[2]*6+[0]+[2]*6+[0];print('PASS win hides automatic recap; explicit review and replay restore exact position')
        assert not errors,errors;b.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':run()
