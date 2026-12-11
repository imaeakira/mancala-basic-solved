"""R18: transient table notice, retry, actual opponent selection and layout.
Normal navigation by default; --bridge uses the existing local HTTP harness.
"""
import re
import urllib.request
import urllib.error
import urllib.parse
import sys
import threading
from pathlib import Path
from adult_test_wait import wait_predicate
from functools import partial
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, Quiet, go
from test_adult_visual_browser import launch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r18'
BRIDGE = '--bridge' in sys.argv


def check_notice(h, browser, tag, w, height, touch):
    gate = threading.Event()
    state = {'fail': False, 'manifest': 0, 'ranges': 0}
    class Held(Quiet):
        def do_GET(self):
            if self.path.endswith('/manifest.json'):
                state['manifest'] += 1
                if not BRIDGE:gate.wait(6)
                if state['fail']:
                    self.send_error(503)
                    return
            if self.path.endswith(('.idx', '.dat')):
                state['ranges'] += 1
            super().do_GET()
    h.server.RequestHandlerClass = partial(Held, directory=str(ROOT / 'site'))
    def boot(page,held=False):
        if not BRIDGE:
            h.boot(page);return
        # Hold the promise in the browser, not the synchronous Python binding.
        # The bridge can otherwise deadlock while a screenshot is requested.
        page.on('pageerror',lambda error:h.errors.append(str(error)))
        def http(path,headers):
            target=urllib.parse.urljoin(h.url,path);h.requests.append(target)
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as error:r=error
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        page.expose_function('__http',http)
        html=(ROOT/'site/adult.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="style.css">','<style>'+(ROOT/'site/style.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="app.mjs"></script>','')
        page.set_content(html)
        page.evaluate('''held=>{const gate=held?new Promise(r=>window.__releaseManifest=r):Promise.resolve();
          window.fetch=async(path,opt={})=>{if(path.endsWith('/manifest.json'))await gate;const r=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}}''',held)
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/name).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for name in ('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs'))
        page.add_script_tag(content=code)
    page = browser.new_page(viewport={'width': w, 'height': height}, is_mobile=touch, has_touch=touch, device_scale_factor=1, reduced_motion='reduce')
    try:
        boot(page,held=True)
        badge = page.locator('#coverage')
        expect(badge).to_be_visible()
        expect(badge).to_have_text('表を確認中…')
        page.screenshot(path=str(OUT / (tag + '_busy.png')))
        gate.set()
        if BRIDGE:page.evaluate("window.__releaseManifest()")
        expect(badge).to_be_hidden()
        expect(badge).to_have_text('')
        assert not any(x in page.locator('header').inner_text() for x in ('全局面','到達局面','局面収録','225,792,840'))
        own = page.locator('.board .pit[data-player="0"]')
        assert wait_predicate(lambda: own.evaluate_all('xs=>xs.length===6&&xs.every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight})'))
        page.screenshot(path=str(OUT / (tag + '_settled.png')))
        # Advanced opponent starts as first player: no table Range request.
        before = state['ranges']
        page.get_by_label('自分の手番').select_option('1')
        page.get_by_label('対局相手').select_option('3')
        page.get_by_role('button', name='新規対局開始').click()
        expect(page.locator('.match-meta strong')).to_contain_text('手番（あなた）',timeout=20000)
        expect(page.get_by_text('相手の直前の判断：上級：',exact=False)).to_be_visible()
        assert state['ranges']==before,(before,state)
        print('PASS',tag,'busy then hidden, board in view, advanced actual match zero Range reads',flush=True)
        if tag=='pc':
            # Same browser, now verify a master turn on a known table position.
            page.get_by_label('対局相手').select_option('4')
            page.get_by_role('button',name='途中盤面から開始').click()
            expect(page.locator('.match-meta strong')).to_contain_text('手番（あなた）',timeout=20000)
            expect(page.get_by_text('相手の直前の判断：',exact=False)).to_be_visible()
            assert state['ranges']>before,state
            assert '中級の読みで代行' not in page.locator('.game-columns > .stack:first-child .note').all_text_contents()[-1]
    finally:
        gate.set();page.close()
    # Failure then explicit retry on a new page, using the same production code.
    if tag=='pc':
        state['fail']=True
        page=browser.new_page(viewport={'width':w,'height':height},reduced_motion='reduce')
        try:
            boot(page)
            expect(page.locator('#coverage')).to_contain_text('勝敗表を読み込めません')
            go(page,'research')
            page.get_by_role('button',name='小さい表の局面').click()
            expect(page.locator('.actions .tag').first).to_have_text('未確認')
            state['fail']=False
            page.get_by_role('button',name='再取得',exact=True).click()
            expect(page.locator('.actions .tag').first).not_to_have_text('未確認')
            expect(page.locator('#coverage')).to_be_hidden()
            print('PASS manifest failure / research retry / exact value / notice clears',flush=True)
        finally:page.close()


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    h=AdultHarness()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            for args in [('pc',1366,657,False),('se',320,568,True),('pixel7',412,839,True)]:
                check_notice(h,browser,*args)
            h.assert_local()
            browser.close()
    finally:h.close()

if __name__=='__main__':run()
