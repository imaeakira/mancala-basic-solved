"""R10 draft/confirm, distinct player roles, actual SVG head geometry.
--bridge is only for restricted hosts; native mode uses real localStorage and reload.
"""
import json
import os
import re
import shutil
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from serve import Handler

class Quiet(Handler):
    def log_message(self, *args):
        pass


def run():
    bridge = '--bridge' in sys.argv
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT/'site')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    key = 'mancala-kids-r3'
    errors = []
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs'))

    def boot(p, stored):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            p.route('**/*', lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
            p.add_init_script(f'''(()=>{{Math.random=()=>0;if(!localStorage.getItem({json.dumps(key)}))localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(stored))})}})()''')
            p.goto(url)
            return
        def http(path, headers):
            target = urllib.parse.urljoin(url, path)
            assert target.startswith(url), target
            try:
                r = urllib.request.urlopen(urllib.request.Request(target, headers=headers), timeout=5)
            except urllib.error.HTTPError as e:
                r = e
            with r:
                return dict(status=r.status, headers=dict(r.headers.items()), body=list(r.read()))
        p.expose_function('__http', http)
        html = (ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
        p.set_content(html)
        p.evaluate('''([key,stored])=>{const m=new Map([[key,JSON.stringify(stored)]]);Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''',[key,stored])
        p.add_script_tag(content=code)

    def saved(p):
        return p.evaluate('(key)=>JSON.parse(localStorage.getItem(key))',key)
    def home(p):
        p.locator('#home-link').click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','home')
    def dress(p):
        p.get_by_role('button',name='きせかえ',exact=False).click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','dress')
        expect(p.locator('[data-avatar].dress-choice')).to_have_count(6)
        assert not p.get_by_role('button',name='これで あそぶ！').count()
    def change(p, avatar='gem', board='sky', stone='pearl'):
        p.locator(f'[data-avatar={avatar}]').click()
        p.locator(f'[data-board-theme={board}].dress-choice').click()
        p.locator(f'[data-stone-theme={stone}].dress-choice').click()
        expect(p.locator('.dress-me svg')).to_have_attribute('data-character',avatar)
        expect(p.locator('#kids')).to_have_attribute('data-board-theme',board)
        expect(p.locator('#kids')).to_have_attribute('data-stone-theme',stone)
    def confirm(p):
        p.get_by_role('button',name='けってい',exact=True).click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','home')
        assert not p.locator('.game-shell').count()
    def looks(p):
        x=saved(p)
        return (x['avatar'],x['boardTheme'],x['stoneTheme'])
    def shot(p,name,full=True):
        p.evaluate('scrollTo(0,0)')
        p.screenshot(path=str(ROOT/'evidence'/f'r10_{name}.png'),full_page=full,animations='disabled')
    def player_pair(p, avatar, opponent):
        players=p.locator('.player svg')
        expect(players).to_have_count(2)
        expect(players.first).to_have_attribute('data-character',opponent)
        expect(players.last).to_have_attribute('data-character',avatar)
        assert players.first.locator('[data-character-body]').get_attribute('d')!=players.last.locator('[data-character-body]').get_attribute('d')
        assert players.first.locator('[data-character-body]').get_attribute('fill')!=players.last.locator('[data-character-body]').get_attribute('fill')

    try:
      with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
        p = b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce')
        boot(p,{'avatar':'mint','boardTheme':'wood','stoneTheme':'candy','sound':False,'speed':'instant','wins':[1,0,0,0]})
        # Legacy selection is migrated when loaded; no saved setting is changed by a preview.
        expect(p.locator('.home-card').filter(has_text='きせかえ').locator('svg')).to_have_attribute('data-character','shell')
        p.locator('#sound').click()  # Save migrated value using a separate setting.
        base=looks(p);assert base==('shell','wood','candy')
        for leave in ('back','home','parent'):
            dress(p);change(p);assert looks(p)==base
            p.locator('#sound').click();assert looks(p)==base
            if leave=='back':p.get_by_role('button',name='‹ もどる').click()
            elif leave=='home':home(p)
            else:p.locator('#parent').click();expect(p.locator('#kids')).to_have_attribute('data-screen','parent');home(p)
            expect(p.locator('#kids')).to_have_attribute('data-screen','home')
            expect(p.locator('#kids')).to_have_attribute('data-board-theme','wood')
            expect(p.locator('.home-card').filter(has_text='きせかえ').locator('svg')).to_have_attribute('data-character','shell')
            assert looks(p)==base
        print('PASS R10 cancel through back/home/parent, including unrelated sound saves')
        dress(p);change(p);shot(p,'dress_phone');p.set_viewport_size({'width':1366,'height':900});shot(p,'dress_pc');confirm(p);assert looks(p)==('gem','sky','pearl');shot(p,'confirmed_home_pc',False)
        p.set_viewport_size({'width':390,'height':844});shot(p,'confirmed_home_phone')
        if bridge:
            q=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');boot(q,saved(p));p.close();p=q
        else:p.reload()
        dress(p);assert looks(p)==('gem','sky','pearl');expect(p.locator('[data-avatar=gem]')).to_have_attribute('aria-pressed','true');expect(p.locator('[data-board-theme=sky].dress-choice')).to_have_attribute('aria-pressed','true');expect(p.locator('[data-stone-theme=pearl].dress-choice')).to_have_attribute('aria-pressed','true');home(p)
        print('PASS R10 confirm to home (no game), three fields, readback')
        # The same central boardShell/player renderer is exercised for every player
        # design, every opponent, two-player, both opening seats, and a real review.
        for avatar in ('petal','shell','gem','berry'):
            home(p);dress(p);change(p,avatar);confirm(p)
            for i,opp in enumerate(('sprout','bud','star','book')):
                home(p);p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();p.locator(f'[data-opponent="{i}"]').click();p.locator('[data-size="1"]').click();p.locator('[data-start-side=first]').click();p.get_by_role('button',name='はじめる！').click();player_pair(p,avatar,opp)
            friend_opponent='petal' if avatar=='shell' else 'shell'
            home(p);p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();p.get_by_role('button',name='ふたりで あそぶ',exact=True).click();p.locator(f'[data-friend-seat="0"][data-avatar="{avatar}"]').click();p.locator(f'[data-friend-seat="1"][data-avatar="{friend_opponent}"]').click();assert p.locator('[data-friend-seat][aria-pressed="true"]').count()==2;p.get_by_role('button',name='はじめる！').click();player_pair(p,avatar,friend_opponent)
            for side in (1,2):
                home(p);p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();p.get_by_role('button',name='4こずつの はじめの れんしゅう',exact=False).click()
                p.locator('[data-opening-side=first]' if side==1 else '[data-opening-side=second]').click()
                player_pair(p,avatar,'star')
            home(p);p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();p.get_by_role('button',name='あそびかた 4つの ステップ').click();player_pair(p,avatar,'sprout')
            home(p);p.get_by_role('button',name='すぐ あそぶ！',exact=False).click()
            for _ in range(100):
                expect(p.locator('.kid-pit.playable, .end-actions button').first).to_be_visible(timeout=15000)
                if p.get_by_role('button',name='ふりかえり',exact=True).count():break
                p.locator('.kid-pit.playable').first.click()
            else:raise AssertionError('no terminal')
            p.get_by_role('button',name='ふりかえり',exact=True).click();player_pair(p,avatar,'sprout')
        print('PASS R10 all four player designs in 16 opponent pairings, two-player, both opening seats, lessons and real review')
        # Inspect the actual production SVG, not copies of its path geometry.
        # Native mode imports the same module; bridge uses the already loaded code.
        render_expr='''async()=>{const a=typeof KID_CAST!=='undefined'?{KID_CAST,KID_GUIDE,KID_AVATARS,seedSVG}:await import('./kids-art.mjs');return [...a.KID_CAST,a.KID_GUIDE,...Object.values(a.KID_AVATARS)].map(c=>({label:c.label||c.name,kind:c.kind,svgs:['happy','think','joy','oops','cheer'].map(m=>a.seedSVG(c,m))}))}'''
        cast=p.evaluate(render_expr)
        grid=b.new_page(viewport={'width':1400,'height':900})
        grid.set_content('''<meta charset=utf-8><style>body{font:18px system-ui;background:#f1f6fb;color:#34465d;padding:20px}h1{font-size:26px}section{display:flex;gap:12px;flex-wrap:wrap}article{background:white;border-radius:16px;border:1px solid #d7deea;text-align:center;padding:8px;width:140px}svg{display:block;width:130px;height:126px;margin:auto}small{display:block}</style><h1>マンカラの もり — すがたの くらべ</h1><h2>あいて・しずく</h2><section id="cast"></section><h2>じぶんだけの すがた</h2><section id="avatars"></section>''')
        grid.evaluate('''cs=>cs.forEach((c,i)=>{const a=document.createElement('article');a.innerHTML=c.svgs[0];const n=document.createElement('strong');n.textContent=c.label;a.append(n);document.querySelector(i<5?'#cast':'#avatars').append(a)})''',cast)
        shot(grid,'cast_sheet',False)
        # Every independently drawn head piece must have substantial fill overlap
        # with the head and a visible portion outside the body. Two petals of Poko
        # must EACH meet the overlap rule (a single attached right edge is not enough).
        geom=grid.evaluate('''cs=>{let cases=0,pieces=0,minOverlap=Infinity;const host=document.createElement('div');host.style='position:absolute;left:0;top:0;visibility:hidden';document.body.append(host);for(const c of cs)for(const markup of c.svgs){host.innerHTML=markup;const svg=host.firstElementChild,body=svg.querySelector('[data-character-body]'),parts=[...svg.querySelectorAll('[data-head-ornament]')];if(!body||!parts.length||c.kind==='bud'&&parts.length!==2)throw Error(c.kind+' missing pieces');for(const part of parts){let shared=0,visible=0,rootArea=0;const box=part.getBBox();for(let x=Math.floor(box.x);x<=box.x+box.width;x++)for(let y=Math.floor(box.y);y<=box.y+box.height;y++){const pt=new DOMPoint(x+.5,y+.5);if(!part.isPointInFill(pt))continue;if(body.isPointInFill(pt)){shared++;if(c.kind==='bud'&&(part===parts[0]?x>=50&&x<=55:x>=93&&x<=98))rootArea++;}else visible++;}if(shared<25||visible<25||c.kind==='bud'&&rootArea<12)throw Error(c.kind+' root area '+shared+' / visible '+visible+' / side root '+rootArea);minOverlap=Math.min(minOverlap,shared);pieces++;}for(const size of [24,48,96,220]){svg.style.width=size+'px';svg.style.height=size+'px';const r=svg.getBoundingClientRect();if(Math.abs(r.width-size)>1||Math.abs(r.height-size)>1)throw Error('scale');cases++;}}host.remove();return {cases,pieces,minOverlap}}''',cast)
        assert geom['cases']==17*5*4 and geom['pieces']>=17*5,geom
        print('PASS R10 actual filled head attachment / expressions / sizes:',geom)
        # Negative control: restoring the old left root must fail the local-root test,
        # even if the rest of the petal is still attached in the middle.
        detached=grid.evaluate('''markup=>{const w=document.createElement('div');w.innerHTML=markup;document.body.append(w);const body=w.querySelector('[data-character-body]'),part=w.querySelector('[data-head-ornament]');const overlap=()=>{let n=0;for(let x=50;x<=55;x++)for(let y=30;y<=55;y++){const pt=new DOMPoint(x+.5,y+.5);if(body.isPointInFill(pt)&&part.isPointInFill(pt))n++;}return n};const before=overlap();part.setAttribute('d',part.getAttribute('d').replace('M52 53','M52 36'));const after=overlap();w.remove();return {before,after}}''',cast[1]['svgs'][0])
        assert detached['before']>=12 and detached['after']<12,detached
        print('PASS R10 negative control (old left root fails):',detached)
        # Side-by-side actual R9 SVG and R10 SVG, without modifying the old image.
        old=(ROOT/'tests/fixtures/r10/poko-r9.svg').read_text(encoding='utf-8')
        grid.set_content('''<meta charset=utf-8><style>body{font:24px system-ui;background:#f7f2fb;color:#34465d;text-align:center}main{display:flex;justify-content:center;gap:40px}article{background:white;border:1px solid #ddd;border-radius:20px;padding:22px}svg{width:380px;height:368px;display:block}</style><h1>ぽこ — 頭の 花</h1><main><article id="old"><h2>R9・直す前</h2></article><article id="new"><h2>R10・直した後</h2></article></main>''')
        grid.evaluate('''([a,b])=>{document.querySelector('#old').insertAdjacentHTML('beforeend',a);document.querySelector('#new').insertAdjacentHTML('beforeend',b)}''',[old,cast[1]['svgs'][0]])
        shot(grid,'poko_before_after',False)
        # All moods, in a separate comparison sheet for visual review.
        grid.set_content('''<meta charset=utf-8><style>body{font:18px system-ui;background:#f5f6fc;color:#34465d}section{display:grid;grid-template-columns:160px repeat(5,1fr);align-items:center;gap:4px;border-bottom:1px solid #ddd}svg{width:105px;height:102px;display:block;margin:auto}h1{font-size:25px}span{text-align:center}</style><h1>すべての すがた・5つの 表情</h1><section><b>なまえ</b><span>いつも</span><span>かんがえ中</span><span>よろこぶ</span><span>おしい</span><span>おうえん</span></section><main></main>''')
        grid.evaluate('''cs=>cs.forEach(c=>{const r=document.createElement('section');const label=document.createElement('b');label.textContent=c.label;r.append(label);for(const s of c.svgs){const w=document.createElement('div');w.innerHTML=s;r.append(w)}document.querySelector('main').append(r)})''',cast)
        shot(grid,'all_moods',True)
        assert not errors,errors
        b.close()
    finally:
        server.shutdown();server.server_close()

if __name__=='__main__':
    run()
