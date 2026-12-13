"""R8 orientation, speed, replay and outfit tests, exact local table.
Use --bridge only when native navigation is blocked; requests reach the same local Range server.
"""
from kids_visual_support import eventually_visual, visual_check, visual_expect
import json, os, re, shutil, sys, threading, urllib.error, urllib.parse, urllib.request
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import sow,terminal
from webdata import Reader
class Quiet(Handler):
    def log_message(self,*args):pass


def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{server.server_port}/';bridge='--bridge' in sys.argv;errors=[];fixture=Reader(ROOT/'site/data')
    def boot(p,shared=None):
        p.on('pageerror',lambda e:errors.append(str(e)))
        if not bridge:
            p.add_init_script('Math.random=()=>0;window.__failFetch=false;const nativeFetch=window.fetch.bind(window);window.fetch=(...args)=>window.__failFetch?Promise.reject(Error("offline")):nativeFetch(...args)');p.goto(url);return
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
        p.set_content(html)
        p.evaluate('''saved=>{const m=new Map(Object.entries(saved));Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.__store=m;window.__failFetch=false;window.fetch=async(path,opt={})=>{if(window.__failFetch)throw Error("offline");const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''',shared or {})
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs'))
        p.add_script_tag(content=code)
    def home(p):p.locator('#home-link').click()
    def start(p,n=1,challenge=False,side='first'):
        home(p);p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click();p.locator(f'[data-size="{n}"]').click();p.locator('[data-opponent="0"]').click();p.locator(f'[data-start-side="{side}"]').click();p.get_by_role('button',name='はじめる！').click();p.locator('[data-speed="instant"]').click()
    def ring(p):return [int(p.locator(f'.kid-pit[data-slot="{i}"] .count').text_content()) for i in range(14)]
    def pick(p,h):
        expect(p.locator(f'[data-slot="{h}"].playable')).to_be_enabled(timeout=15000);p.locator(f'[data-slot="{h}"]').tap()
    def ready(p):expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
    def shot(p,name,full=True):p.screenshot(path=str(ROOT/'evidence'/f'r8_{name}.png'),full_page=full,animations='disabled')
    def saved(p):return p.evaluate('JSON.parse(localStorage.getItem("mancala-kids-r3")||"{}")')
    def rect(p,slot):return p.locator(f'.kid-pit[data-slot="{slot}"]').bounding_box()
    @eventually_visual
    def assert_side(p):
        p.wait_for_function('''()=>{const w=document.querySelector('.board-wrap');if(!w||w.dataset.layout!=='side')return false;const a=[...w.querySelectorAll('.kid-pit')].map(x=>x.getBoundingClientRect());return a[13].x<a[0].x&&a[5].x<a[6].x&&Math.abs(a[13].y-a[6].y)<1&&w.scrollWidth<=w.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth}''')
        p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
        assert p.locator('.board-wrap').get_attribute('data-layout')=='side'
        # One DOM/layout snapshot: individual Playwright bounding_box calls can
        # straddle a viewport resize/compositor frame or auto-scroll.
        rects=p.locator('.kid-pit').evaluate_all('xs=>xs.map(x=>{const r=x.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,goal:x.classList.contains("goal")}})')
        a,b=rects[13],rects[6]
        assert a['x']<rects[0]['x']<rects[5]['x']<b['x'] and a['x']<rects[12]['x']<rects[7]['x']<b['x'],(p.viewport_size,rects)
        assert abs(a['y']-b['y'])<1 and rects[0]['y']>rects[12]['y'],(p.viewport_size,rects)
        # 44px is for holes that can be chosen. The two goals are not targets: on
        # 360-379px phones they give up width for the screen margin (R32), but
        # never below 38px, and everything in them must still fit (checked below).
        assert all(r['width']>=(37.9 if r['goal'] else 44) and r['height']>=44 for r in rects),(p.viewport_size,rects)
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), (p.viewport_size,p.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth,off:[...document.querySelectorAll("body *")].filter(x=>x.getBoundingClientRect().right>innerWidth+1).slice(0,30).map(x=>[x.tagName,String(x.className),x.getBoundingClientRect().right])})'))
        assert p.locator('.board-wrap').evaluate('x=>x.scrollWidth<=x.clientWidth+1'),(p.viewport_size,p.locator('.board-wrap').evaluate('x=>({w:x.clientWidth,sw:x.scrollWidth,children:[...x.querySelectorAll(".kid-board,.kid-pit,.goal-owner,.goal-word,.count")].map(y=>({c:y.className,l:y.getBoundingClientRect().left,r:y.getBoundingClientRect().right,sw:y.scrollWidth,w:y.clientWidth,gap:getComputedStyle(y).gap,pad:getComputedStyle(y).padding}))})'))
        for i in [6,13]:
            goal=p.locator(f'.kid-pit[data-slot="{i}"]');assert goal.locator('.goal-word').text_content()=='ゴール';assert goal.locator('.goal-word').evaluate('x=>{const r=document.createRange();r.selectNodeContents(x);return r.getClientRects().length===1}')
            assert goal.evaluate('''g=>{const b=g.getBoundingClientRect();return [...g.querySelectorAll('.goal-owner,.goal-word,.count,.pit-number,.marble')].every(x=>{const r=document.createRange();r.selectNodeContents(x);const t=x.matches('.marble')?x.getBoundingClientRect():r.getBoundingClientRect();return !t.width||(t.left>=b.left&&t.right<=b.right)})}'''),(p.viewport_size,i,'goal contents overflow')
    def finish(p):
        for _ in range(150):
            expect(p.locator('.kid-pit.playable, .end-actions button').first).to_be_visible(timeout=15000)
            if p.get_by_role('button',name='もういっかい！',exact=True).count():return
            ready(p);p.locator('.kid-pit.playable').first.tap()
        raise AssertionError('game not finished')
    def mark(p,cls='marked'):return [int(x) for x in p.locator(f'.kid-pit.{cls}').evaluate_all('xs=>xs.map(x=>x.dataset.slot)')]
    try:
      with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        # One page, orientation and resizing in both directions. All visible without horizontal scroll
        # at requested widths. No geometry depends on a "layout allowed" breakpoint.
        p=b.new_page(viewport={'width':1366,'height':657},has_touch=True,reduced_motion='reduce');boot(p);start(p)
        assert p.locator('.board-wrap').get_attribute('data-layout')=='side';assert p.locator('[data-layout-choice]').count()==0;before=ring(p)
        for w,h,label in [(1366,657,'pc'),(390,844,'phone390'),(360,780,'phone360'),(780,360,'landscape780'),(700,360,'landscape700')]:
            p.set_viewport_size({'width':w,'height':h});p.wait_for_function(f'innerWidth==={w} && innerHeight==={h}');p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))');p.evaluate('scrollTo(0,0)');assert_side(p);assert ring(p)==before;shot(p,'side_'+label,full=False)
            assert ring(p)==before
            p.evaluate('scrollTo(0,0)');assert_side(p)
        print('PASS R8 same left/right geometry in 1366/390/360/780/700, 44px targets, goals unbroken, rotate and toggle preserve exact board')
        # Visible four speeds, default normal on a new install, explicit settings persistence.
        q=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');boot(q);q.get_by_role('button',name='すぐ あそぶ！',exact=False).click();expect(q.locator('.speed-choice')).to_have_count(4)
        assert q.locator('.speed-choice').all_text_contents()==['ゆっくり','ふつう','はやい','すぐ'];assert q.locator('[data-speed=normal]').get_attribute('aria-pressed')=='true';shot(q,'four_speeds');q.locator('[data-speed=slow]').click();assert saved(q)['speed']=='slow' and saved(q)['speedVersion']==2
        print('PASS R8 four visible speeds, normal default, explicit slow persisted')
        # Dress-up uses real preview and saves independent preferences, then confirms to home before starting a real game.
        home(q);q.get_by_role('button',name='きせかえ',exact=False).click();expect(q.locator('[data-avatar]')).to_have_count(6);expect(q.locator('[data-board-theme].dress-choice')).to_have_count(3);expect(q.locator('[data-stone-theme].dress-choice')).to_have_count(3)
        q.locator('[data-avatar=berry]').click();q.locator('[data-board-theme=sky].dress-choice').click();q.locator('[data-stone-theme=jewel].dress-choice').click();assert saved(q)['avatar']=='petal' and saved(q)['boardTheme']=='wood' and saved(q)['stoneTheme']=='candy';sample=ring(q);avatar=q.locator('.dress-me svg').evaluate('x=>x.outerHTML');assert '#ac4280' in avatar;visual_expect(q, lambda: q.locator('.stone-swatch').evaluate_all('xs=>new Set(xs.map(x=>getComputedStyle(x.querySelector(".marble")).backgroundImage)).size===3'));visual_expect(q, lambda: q.locator('.stone-swatch[data-preview-stone=jewel] .marble').first.evaluate('x=>getComputedStyle(x).backgroundImage')==q.locator('.dress-preview .marble').first.evaluate('x=>getComputedStyle(x).backgroundImage'));shot(q,'dress_phone')
        q.set_viewport_size({'width':1366,'height':900});shot(q,'dress_pc',full=False);q.get_by_role('button',name='けってい',exact=True).click();assert q.locator('#kids').get_attribute('data-screen')=='home';assert saved(q)['avatar']=='berry' and saved(q)['boardTheme']=='sky' and saved(q)['stoneTheme']=='jewel';q.get_by_role('button',name='すぐ あそぶ！',exact=False).click();assert ring(q)==[1]*6+[0]+[1]*6+[0];assert '#ac4280' in q.locator('.player').last.locator('svg').evaluate('x=>x.outerHTML');assert q.locator('#kids').get_attribute('data-board-theme')=='sky' and q.locator('#kids').get_attribute('data-stone-theme')=='jewel';shot(q,'dress_game',full=False)
        if bridge:
            shared=q.evaluate('Object.fromEntries(window.__store)');z=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');boot(z,shared)
        else:
            # R25: reloading the same tab resumes the round in progress (the quick game started above), so go home
            # first; this part checks that the dress-up choices read back after a reload.
            q.reload();z=q;expect(z.locator('#kids')).to_have_attribute('data-screen','game');home(z)
        z.get_by_role('button',name='きせかえ',exact=False).click();assert ring(z)==sample;assert z.locator('[data-avatar=berry]').get_attribute('aria-pressed')=='true';assert z.locator('[data-board-theme=sky].dress-choice').get_attribute('aria-pressed')=='true';assert z.locator('[data-stone-theme=jewel].dress-choice').get_attribute('aria-pressed')=='true';assert saved(z)['speed']=='slow';z.close()
        print('PASS R8 avatar, board and stone swatches, real preview and game, independent readback')
        # 24 stones, first-leftmost game used in the feedback: child actually wins despite proven bad opening.
        p.set_viewport_size({'width':1366,'height':657});start(p,2);finish(p);expect(p.locator('.game-message')).to_contain_text('きみの かち');expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);expect(p.locator('.round-tip')).to_be_hidden();expect(p.get_by_role('button',name='ここから やってみる！',exact=True)).to_have_count(0);p.get_by_role('button',name='ふりかえり',exact=True).click();expect(p.locator('.review-result')).to_contain_text('きみの かち');expect(p.locator('.review-copy')).to_contain_text('あいてが かてる てを つづけると');assert mark(p)==[5] and mark(p,'last')==[0];assert ring(p)==[2]*6+[0]+[2]*6+[0]
        # Essential explanation and controls visible without scrolling on the reported PC size.
        for sel in ['.kid-board','.review-copy','.review-nav','.review-links']:
            def review_box():
                r=p.locator(sel).bounding_box();assert r and r['y']>=0 and r['y']+r['height']<=657,(sel,r)
            visual_check(p,review_box)
        shot(p,'review_pc',full=False);p.set_viewport_size({'width':390,'height':844});shot(p,'review_phone');startpos=ring(p);p.get_by_role('button',name='つぎの て ›',exact=True).click();nextp,same,_,goals=sow((2,)*12,0);physical=nextp if same else nextp[6:]+nextp[:6];assert ring(p)==list(physical[:6])+[goals[0]]+list(physical[6:])+[goals[1]];p.get_by_role('button',name='‹ まえの て',exact=True).click();assert ring(p)==startpos
        p.get_by_role('button',name='かてる ての さきを みる').click();expect(p.locator('.game-message')).to_contain_text('6ばんは かてる て');p.get_by_role('button',name='つぎの てを みる ›').click();expect(p.locator('.game-message')).to_contain_text('いまは よめない');assert not p.get_by_role('button',name='つぎの てを みる ›').count();shot(p,'review_unknown');p.get_by_role('button',name='じっさいの てに もどる').click();assert ring(p)==startpos;print('PASS R8 real 24-stone win suppresses automatic recap but retains proof, compact replay, forward/back, verified opening then stops on missing table')
        # Actual 12-stone challenge, known reachable missed-win position inside the 10-stone table.
        if '--throttle' in sys.argv:
            cdp=p.context.new_cdp_session(p);cdp.send('Emulation.setCPUThrottlingRate',{'rate':20})
        start(p,1,True)
        for h in [0,1,3,2]:pick(p,h);ready(p)
        pick(p,0);finish(p);expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000);stored=saved(p);assert any(n['board']==[1,0,0,1,3,2,0,0,0,0,0,3] and n['hole']==0 for n in stored['notes']);p.get_by_role('button',name='ふりかえり',exact=True).click();expect(p.locator('.review-nav')).to_be_visible()
        target=[1,0,0,1,3,2,0,0,0,0,0,3]
        # Locate the exact missed-win board in actual history (there may be earlier points).
        while not p.get_by_role('button',name='‹ まえの て').is_disabled():p.get_by_role('button',name='‹ まえの て').click()
        for _ in range(100):
            r=ring(p)
            if r[:6]+r[7:13]==target and p.get_by_role('button',name='かてる ての さきを みる').count():break
            p.get_by_role('button',name='つぎの て ›',exact=True).click()
        else:raise AssertionError('actual known board not found')
        actual_goals=[r[6],r[13]];p.get_by_role('button',name='かてる ての さきを みる').click();board=tuple(target);turn=0;goals=actual_goals[:];moves_seen=0;opponent_seen=False
        for _ in range(100):
            if terminal(board) is not None:break
            expect(p.get_by_role('button',name='つぎの てを みる ›')).to_be_visible();slots=mark(p) if turn==0 else mark(p,'last');assert len(slots)==1;h=slots[0]-7*turn;a=fixture.actions(board);assert next(x['value'] for x in a if x['hole']==h+1)==(1 if turn==0 else 0)
            if turn==1:assert all(x['value']==0 for x in a);opponent_seen=True
            if moves_seen==1:shot(p,'review_line_phone')
            p.get_by_role('button',name='つぎの てを みる ›').click();board,same,_,delta=sow(board,h);goals[turn]+=delta[0];goals[1-turn]+=delta[1];turn=turn if same else 1-turn;moves_seen+=1
            physical=board if turn==0 else board[6:]+board[:6];expect(p.locator('.review-step')).to_contain_text(f'{moves_seen}て');assert ring(p)==list(physical[:6])+[goals[0]]+list(physical[6:])+[goals[1]]
        else:raise AssertionError('line not terminal')
        assert (turn if terminal(board)==1 else 1-turn)==0 and opponent_seen;expect(p.locator('.game-message')).to_contain_text('きみの かち');assert saved(p)==stored;shot(p,'review_line_end');print(f'PASS R8 real 10-stone missed win: exact line to terminal, {moves_seen} legal steps, opponent responses certified, no reward or record mutation')
        if '--throttle' in sys.argv:
            cdp.send('Emulation.setCPUThrottlingRate',{'rate':1});print('PASS R8 CPU throttle 20x for challenge/review')
        assert not errors,errors;b.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':run()
