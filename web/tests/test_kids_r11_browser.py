"""R11 decision/start bar at four requested sizes, including actual hit testing.
Use --bridge only when native navigation is blocked (same adapter as R10).
"""
from kids_visual_support import eventually_visual, visual_check
import json, os, re, shutil, sys, threading, urllib.error, urllib.parse, urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from serve import Handler

class Quiet(Handler):
    def log_message(self, *args): pass


def run():
    bridge = '--bridge' in sys.argv
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT / 'site')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    key = 'mancala-kids-r3'
    out = ROOT / 'evidence' / 'r11'; out.mkdir(parents=True, exist_ok=True)
    errors, records = [], []
    files = ('model.mjs', 'data.mjs', 'ai.mjs', 'config.mjs', 'kids-core.mjs', 'kids-coach.mjs', 'kids-art.mjs', 'kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT / 'site' / n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)

    def boot(p):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            p.route('**/*', lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
            p.add_init_script("""Math.random=()=>0;if(!localStorage.getItem('mancala-kids-r3'))localStorage.setItem('mancala-kids-r3',JSON.stringify({teacherMet:true}))"""); p.goto(url); return
        def http(path, headers):
            target = urllib.parse.urljoin(url, path); assert target.startswith(url), target
            try: r = urllib.request.urlopen(urllib.request.Request(target, headers=headers), timeout=5)
            except urllib.error.HTTPError as e: r = e
            with r: return dict(status=r.status, headers=dict(r.headers.items()), body=list(r.read()))
        p.expose_function('__http', http)
        html = (ROOT / 'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">', '<style>' + (ROOT / 'site/kids.css').read_text(encoding='utf-8') + '</style>').replace('<script type="module" src="kids.mjs"></script>', '')
        p.set_content(html)
        p.evaluate('''()=>{const m=new Map([['mancala-kids-r3',JSON.stringify({teacherMet:true})]]);Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''')
        p.add_script_tag(content=code)

    def settle(p): p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    def screen(p, name): expect(p.locator('#kids')).to_have_attribute('data-screen', name)
    def shot(p, name): p.screenshot(path=str(out / f'{name}.png'), animations='disabled')

    @eventually_visual
    def visible_target(b, minimum=44):
        # No auto-scroll: ensure the actual hit target, not just its rectangle, is visible.
        r = b.evaluate('''b=>{const r=b.getBoundingClientRect(),pts=[[.5,.5],[.15,.2],[.85,.2],[.15,.8],[.85,.8]];return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom,vw:innerWidth,vh:innerHeight,ok:pts.every(([x,y])=>b.contains(document.elementFromPoint(r.x+r.width*x,r.y+r.height*y)))}}''')
        assert r['x'] >= -.5 and r['y'] >= -.5 and r['right'] <= r['vw'] + .5 and r['bottom'] <= r['vh'] + .5 and r['w'] >= minimum and r['h'] >= minimum and r['ok'], r
        return r

    @eventually_visual
    def band(p, label, initial=False):
        settle(p); a = p.get_by_role('button', name=label, exact=True); expect(a).to_have_count(1)
        r = visible_target(a)
        g = p.evaluate('''()=>{const bar=document.querySelector('.selection-action'),b=document.body;return {barY:bar.getBoundingClientRect().top,scrollBottom:b.getBoundingClientRect().bottom,scrollTop:b.scrollTop,scrollHeight:b.scrollHeight,clientHeight:b.clientHeight,windowY:scrollY,docWidth:document.documentElement.scrollWidth,vw:innerWidth}}''')
        assert abs(g['barY'] - g['scrollBottom']) <= 1 and g['docWidth'] <= g['vw'], g
        if initial: assert g['scrollTop'] == 0 and g['windowY'] == 0, g
        return r, g

    def tap_action(p, label):
        r, _ = band(p, label); p.touchscreen.tap(r['x'] + r['w'] / 2, r['y'] + r['h'] / 2)
    def selection(p, selector, label):
        b = p.locator(selector); b.evaluate("b=>b.scrollIntoView({block:'center',inline:'nearest'})"); settle(p)
        r = visible_target(b); p.touchscreen.tap(r['x'] + r['w'] / 2, r['y'] + r['h'] / 2)
        expect(b).to_have_attribute('aria-pressed', 'true'); band(p, label)
    def bottom(p, label):
        p.evaluate('document.body.scrollTop=document.body.scrollHeight')
        def check_bottom():
            r,g=band(p,label)
            assert abs(g['scrollTop'] - max(0, g['scrollHeight'] - g['clientHeight'])) <= 1, g
            assert p.locator('footer').evaluate('x=>x.getBoundingClientRect().bottom') <= g['barY'] + 1
            return r,g
        return visual_check(p, check_bottom)
    def leave(p, target):
        screen(p, target); assert p.locator('.selection-action').count() == 0
        assert not p.evaluate("document.documentElement.classList.contains('selection-active')")
        assert p.evaluate('scrollY===0 && document.body.scrollTop===0')
    def looks(p):
        return p.evaluate('''key=>{const s=JSON.parse(localStorage.getItem(key)||'{}');return [s.avatar,s.boardTheme,s.stoneTheme]}''', key)
    def open_mode(p, mode):
        p.locator('#home-link').click(); screen(p, 'home')
        if mode == 'dress':
            p.get_by_role('button', name='きせかえ', exact=False).click(); screen(p, 'dress')
        else:
            p.get_by_role('button', name='ヒントなしで ちょうせん' if mode == 'challenge' else 'じぶんで えらぶ', exact=False).click(); screen(p, 'setup')
            if mode == 'friend':
                p.get_by_role('button', name='ふたりで あそぶ', exact=True).click(); expect(p.locator('h1')).to_have_text('ふたりで あそぶ')
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
            for w,h,name in [(390,844,'phone390'),(375,667,'phone375'),(844,390,'landscape844'),(1366,657,'pc1366')]:
                p = b.new_page(viewport={'width':w,'height':h}, has_touch=True, reduced_motion='reduce'); boot(p)
                for mode in ('dress','setup','challenge','friend'):
                    label = 'けってい' if mode == 'dress' else 'はじめる！'
                    open_mode(p, mode); first, geom = band(p, label, initial=True)
                    visible_target(p.get_by_role('button',name='‹ もどる',exact=True), minimum=30)
                    shot(p, f'{mode}_{name}_initial')
                    # Tap immediately, without allowing Playwright to scroll the button.
                    tap_action(p,label); leave(p,'home' if mode=='dress' else 'game')
                    open_mode(p,mode); band(p,label,initial=True)
                    if mode == 'dress':
                        selection(p,'[data-avatar=berry].dress-choice',label)
                        selection(p,'[data-board-theme=garden].dress-choice',label)
                        selection(p,'[data-stone-theme=pearl].dress-choice',label)
                        expect(p.locator('.dress-me svg')).to_have_attribute('data-character','berry')
                        expect(p.locator('#kids')).to_have_attribute('data-stone-theme','pearl')
                        assert looks(p) != ['berry','garden','pearl']
                    else:
                        if mode != 'friend': selection(p,'[data-opponent="3"]',label)
                        selection(p,'[data-size="4"]',label)
                        if mode != 'friend': selection(p,'[data-start-side=random]',label)
                    shot(p, f'{mode}_{name}_last_choice')
                    if mode=='dress':
                        # Even the preview's farthest pits remain visible by scrolling.
                        # (The whole preview need not fit in a short landscape viewport.)
                        for slot in (0,5,7,12,6,13):
                            pit=p.locator(f'.dress-preview [data-slot="{slot}"]')
                            pit.evaluate("b=>b.scrollIntoView({block:'center',inline:'nearest'})"); settle(p)
                            visible_target(pit); band(p,label)
                    # Exercise a real wheel gesture as well as scrolling to specific choices.
                    p.evaluate('document.body.scrollTop=0'); settle(p)
                    scrollable=p.evaluate('document.body.scrollHeight>document.body.clientHeight+5')
                    if scrollable:
                        p.mouse.move(w/2,min(160,h/3)); p.mouse.wheel(0,240)
                        p.wait_for_function('document.body.scrollTop>0'); band(p,label)
                    end, end_geom = bottom(p,label)
                    assert abs(first['y']-end['y']) <= 1
                    shot(p, f'{mode}_{name}_bottom'); tap_action(p,label)
                    if mode == 'dress':
                        leave(p,'home'); assert looks(p)==['berry','garden','pearl']
                        open_mode(p,mode); band(p,label,initial=True); selection(p,'[data-avatar=gem].dress-choice',label); bottom(p,label)
                        back=p.get_by_role('button',name='‹ もどる',exact=True); back.evaluate("b=>b.scrollIntoView({block:'center'})"); settle(p); visible_target(back,minimum=30); back.click()
                        leave(p,'home'); assert looks(p)==['berry','garden','pearl']
                    else:
                        leave(p,'game'); expect(p.locator('.kid-pit:not(.goal) .count')).to_have_text(['4']*12)
                        if mode=='challenge':
                            assert p.get_by_role('button',name='ヒント',exact=True).count()==0
                            assert p.get_by_role('button',name='ひとつ もどす',exact=True).count()==0
                    records.append({'screen':mode,'viewport':[w,h],'initial':first,'bottom':end,'initial_geometry':geom,'bottom_geometry':end_geom})
                    print(f'PASS {mode} {w}x{h}: button y={first["y"]:.1f}–{first["bottom"]:.1f}; initial tap, last choices, scroll, bottom tap and exit',flush=True)
                p.close()
            p=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce'); boot(p); open_mode(p,'dress'); selection(p,'[data-avatar=gem].dress-choice','けってい')
            for w,h in [(844,390),(375,667),(1366,657),(390,844)]:
                p.set_viewport_size({'width':w,'height':h}); band(p,'けってい'); expect(p.locator('[data-avatar=gem]')).to_have_attribute('aria-pressed','true')
            tap_action(p,'けってい'); leave(p,'home'); assert looks(p)[0]=='gem'
            print('PASS rotation/resize: visible action and preserved draft',flush=True)
            assert not errors,errors
            (out/'geometry.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); b.close()
    finally: server.shutdown(); server.server_close()

if __name__=='__main__': run()
