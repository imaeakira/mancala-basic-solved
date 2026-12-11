"""R8: portrait and landscape, unscrolled, ready-to-play entry screen. Normal navigation by default.
--chrome uses installed Chrome; --bridge uses exact source via local HTTP in restricted sandboxes.
"""
import json, re, sys, threading, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from adult_test_wait import retry_geometry
from functools import partial
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
from test_adult_visual_browser import launch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import INITIAL, sow
OUT=ROOT/'evidence/adult_r8'
BRIDGE='--bridge' in sys.argv

class Quiet(Handler):
    def log_message(self,*args):pass


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    url=f'http://127.0.0.1:{server.server_port}/';errors=[];requests=[];metrics=[];other_metrics=[]

    def boot(p,fragment='',offline=False):
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('request',lambda r:requests.append(r.url))
        if not BRIDGE:
            if offline:p.route('**/manifest.json',lambda r:r.abort())
            p.goto(url+'adult.html'+fragment);return
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target
            requests.append(target)
            if offline and target.endswith('/manifest.json'):return dict(status=503,headers={},body=[])
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/adult.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'site/style.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="app.mjs"></script>','')
        p.set_content(html)
        p.evaluate('''fragment=>{if(fragment)location.hash=fragment;
          window.fetch=async(path,opt={})=>{const r=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}}''',fragment)
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'))
        p.add_script_tag(content=code)

    @retry_geometry
    def assert_entry(p):
        expect(p.locator('nav [aria-current=page]')).to_have_count(1)
        expect(p.locator('nav [data-tab=play]')).to_have_attribute('aria-current','page')
        expect(p.locator('h1')).to_have_text('対局')
        expect(p.locator('.match-meta strong')).to_have_text('先手の手番（あなた）')
        expect(p.get_by_label('自分の手番')).to_have_value('0')
        expect(p.get_by_label('対局相手')).to_have_value('0')
        expect(p.locator('.board .pit:enabled')).to_have_count(6)
        expect(p.locator('.board .pit:disabled')).to_have_count(6)
        expect(p.locator('.board .goal')).to_have_count(2)
        assert ring(p)==list(INITIAL[:6])+[0]+list(INITIAL[6:])+[0]
        # A visible locator alone does NOT mean it is inside the initial viewport.
        # Measure all 14 controls, the entire board and rule navigation, before
        # clicking anything; no Playwright auto-scroll or full-page screenshot.
        report=p.evaluate('''()=>{
          const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height,right:r.right,bottom:r.bottom}};
          const board=document.querySelector('.game-stage .board'),holes=[...board.querySelectorAll('.pit,.goal')];
          const inside=r=>r.x>=0&&r.y>=0&&r.right<=innerWidth&&r.bottom<=innerHeight;
          const enabled=holes.filter(e=>!e.disabled);
          return {viewport:[innerWidth,innerHeight],scroll:[scrollX,scrollY],board:rect(board),allInView:[board,...holes,document.querySelector('nav [data-tab=learn]')].every(e=>inside(rect(e))),
            minPitWidth:Math.min(...holes.filter(e=>e.matches('.pit')).map(e=>rect(e).width)),minPitHeight:Math.min(...holes.filter(e=>e.matches('.pit')).map(e=>rect(e).height)),
            hit:enabled.every(e=>{const r=rect(e);return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('button')===e}),
            noOverflow:document.documentElement.scrollWidth<=innerWidth,
            leftGoal:rect(board.querySelector('.top-goal')),rightGoal:rect(board.querySelector('.bottom-goal')),firstPit:rect(board.querySelector('.pit')),pits:holes.filter(e=>e.matches('.pit')).map(rect)};
        }''')
        assert report['scroll']==[0,0] and report['allInView'] and report['hit'] and report['noOverflow'],report
        assert report['minPitWidth']>=44 and report['minPitHeight']>=44,report
        assert report['board']['bottom']+12<=report['viewport'][1],report  # include the wooden edge / shadow margin
        assert report['leftGoal']['right']<=min(x['x'] for x in report['pits']) and report['rightGoal']['x']>=max(x['right'] for x in report['pits']),report
        for goal in (report['leftGoal'],report['rightGoal']):
            assert goal['y']<=min(x['y'] for x in report['pits']) and goal['bottom']>=max(x['bottom'] for x in report['pits']),report
        return report

    def ring(p):return p.locator('.board [data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')

    def first_move(p,touch=False,unscrolled=True):
        # Raw viewport coordinates exercise a real first move without allowing the
        # automation framework to scroll the chosen hole into view.
        r=p.locator('.board [data-slot="2"]').bounding_box();x=r['x']+r['width']/2;y=r['y']+r['height']/2
        if touch:p.touchscreen.tap(x,y)
        else:p.mouse.click(x,y)
        expect(p.locator('.history span')).to_have_count(1)
        expect(p.locator('.board.sowing')).to_have_count(0,timeout=10000)
        expect(p.locator('.game-event')).to_contain_text('もう一度自分の番')
        child,same,last,goals=sow(INITIAL,2);assert same and last==6
        assert ring(p)==list(child[:6])+[goals[0]]+list(child[6:])+[goals[1]]
        expect(p.locator('.match-meta strong')).to_have_text('先手の手番（あなた）')
        if unscrolled:
            assert p.evaluate('scrollY')==0
            p.wait_for_function('()=>{const r=document.querySelector(".game-stage .board").getBoundingClientRect();return r.top>=0&&r.bottom+12<=innerHeight&&r.left>=0&&r.right<=innerWidth}')

    @retry_geometry
    def assert_side_board(board,mode,w,min_width=44):
        # Geometry of every shared board, not just the initial match. A scroll
        # here is intentional: these are study screens, not the entry test.
        expect(board.locator('.pit')).to_have_count(12)
        expect(board.locator('.goal')).to_have_count(2)
        board.scroll_into_view_if_needed()
        report=board.evaluate("""b=>{
          const r=e=>{const a=e.getBoundingClientRect();return {left:a.left,right:a.right,top:a.top,bottom:a.bottom,width:a.width,height:a.height}};
          const pits=[...b.querySelectorAll('.pit')],rects=pits.map(r),left=r(b.querySelector('.top-goal')),right=r(b.querySelector('.bottom-goal'));
          const usable=pits.filter(e=>!e.disabled);
          return {viewport:[innerWidth,innerHeight],board:r(b),left,right,pits:rects,scrollWidth:document.documentElement.scrollWidth,
            minWidth:Math.min(...rects.map(a=>a.width)),minHeight:Math.min(...rects.map(a=>a.height)),enabled:usable.length,
            hit:usable.every(e=>{const a=r(e);return document.elementFromPoint((a.left+a.right)/2,(a.top+a.bottom)/2)?.closest('button')===e}),
            overlap:rects.some((a,i)=>rects.slice(i+1).some(b=>Math.min(a.right,b.right)-Math.max(a.left,b.left)>.1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>.1))};
        }""")
        assert report['viewport'][0]==w and report['scrollWidth']<=w,report
        assert report['board']['left']>=0 and report['board']['right']<=w,report
        assert report['minWidth']>=min_width and report['minHeight']>=44 and not report['overlap'],report
        assert report['left']['right']<=min(x['left'] for x in report['pits']) and report['right']['left']>=max(x['right'] for x in report['pits']),report
        for goal in (report['left'],report['right']):
            assert goal['top']<=min(x['top'] for x in report['pits']) and goal['bottom']>=max(x['bottom'] for x in report['pits']),report
        # Enabled holes must actually receive a pointer at their centers.
        assert report['hit'],(mode,report)
        other_metrics.append(dict(mode=mode,**report))

    def other_boards(p,w):
        def go(tab):
            p.locator(f'nav [data-tab={tab}]').click()
            expect(p.locator(f'nav [data-tab={tab}]')).to_have_attribute('aria-current','page')
        go('learn');assert_side_board(p.locator('.board'),'learn',w)
        go('practice');assert_side_board(p.locator('.board'),'practice',w)
        go('puzzles');expect(p.locator('.board .pit:enabled').first).to_be_enabled();assert_side_board(p.locator('.board'),'puzzles',w)
        go('research');expect(p.locator('.board-editor input')).to_have_count(12);assert_side_board(p.locator('.board'),'research_edit',w)
        p.get_by_role('button',name='手順探索').click();expect(p.get_by_label('探索の開始盤面')).to_be_visible();assert_side_board(p.locator('.board'),'research_tree',w)
        go('results');expect(p.locator('#result-opening .board')).to_have_count(1);assert_side_board(p.locator('#result-opening .board'),'results_tree',w);assert_side_board(p.locator('#result-mistakes .board'),'results_example',w)
        print(f'PASS {w}px: seven study boards, side goals and >=44px nonoverlapping pits',flush=True)

    try:
        with sync_playwright() as pw:
            b=launch(pw)
            for name,w,h,touch in [('pc',1366,657,False),('phone',390,844,True),('phone360',360,780,True),('phone350',350,780,True),('phone349',349,780,True),('phone320',320,740,True),('landscape844',844,390,True),('landscape740',740,360,True),('landscape640',640,360,True)]:
                p=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=touch,has_touch=touch)
                boot(p);assert p.evaluate('location.hash')==''
                # Wait only for page render, then for the coverage label to settle;
                # keep the original scroll position throughout.
                assert_entry(p);expect(p.locator('#coverage')).to_be_hidden();expect(p.locator('#coverage')).to_have_text('')
                report=assert_entry(p);metrics.append(dict(name=name,**report))
                p.screenshot(path=str(OUT/(name+'_initial.png')),full_page=False,animations='disabled')
                first_move(p,touch);print(f'PASS {name} {w}x{h}: default match, entire board visible, first move without scroll: {report}',flush=True)
                p.close()
            p=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce');boot(p,'#unknown-tab',offline=True);assert_entry(p);expect(p.locator('#coverage')).to_contain_text('勝敗表を読み込めません');assert_entry(p);first_move(p,True)
            print('PASS unknown fragment falls back to playable match, even without manifest',flush=True)
            p.locator('nav [data-tab=learn]').click();expect(p.locator('nav [data-tab=learn]')).to_have_attribute('aria-current','page');expect(p.locator('h1')).to_contain_text('ルール');expect(p.locator('.lessonsteps button')).to_have_count(5)
            p.locator('.brand').click();expect(p.locator('nav [data-tab=play]')).to_have_attribute('aria-current','page');expect(p.locator('.history span')).to_have_count(1)
            for fragment in ('not-a-tab',''):
                p.locator('nav [data-tab=learn]').click();expect(p.locator('nav [data-tab=learn]')).to_have_attribute('aria-current','page')
                p.evaluate('fragment=>location.hash=fragment',fragment);expect(p.locator('nav [data-tab=play]')).to_have_attribute('aria-current','page');expect(p.locator('.history span')).to_have_count(1)
            p.close()
            p=b.new_page(viewport={'width':1366,'height':657});boot(p,'#learn');expect(p.locator('nav [data-tab=learn]')).to_have_attribute('aria-current','page');expect(p.locator('h1')).to_contain_text('ルール');p.locator('nav [data-tab=play]').click();assert_entry(p);p.close()
            print('PASS explicit rule deep link, rule navigation and brand return',flush=True)
            assert not errors,errors
            assert all(x.startswith(url) or x.startswith(('about:','data:','blob:')) for x in requests),requests
            assert not any('kids' in x or x.endswith('/index.html') or x.endswith('/research.json') for x in requests),requests
            print('PASS no page errors, external or child requests; research remains lazy on entry',flush=True)
            for w,h in [(320,740),(349,780),(360,780),(390,844),(844,390)]:
                p=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1,is_mobile=True,has_touch=True,reduced_motion='reduce');boot(p);other_boards(p,w);p.close()
            # A split desktop window below 320px cannot fit six 44px holes
            # plus both goals; keep all eight columns and exercise the smaller holes.
            p=b.new_page(viewport={'width':280,'height':740},reduced_motion='reduce');boot(p)
            expect(p.locator('.board .pit:enabled')).to_have_count(6)
            assert_side_board(p.locator('.board'),'split280',280,min_width=36)
            first_move(p,unscrolled=False);p.close();print('PASS 280px split window: side goals and first move',flush=True)
            assert not errors,errors
            assert all(x.startswith(url) or x.startswith(('about:','data:','blob:')) for x in requests),requests
            assert not any('kids' in x or x.endswith('/index.html') for x in requests),requests
            b.close()
        (OUT/'viewport_metrics.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        (OUT/'study_board_metrics.json').write_text(json.dumps(other_metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('BROWSER PASS: 12 entry scenarios, 35 study board checks and 1 split window')
    finally:server.shutdown();server.server_close();worker.join()

if __name__=='__main__':run()
