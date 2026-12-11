"""R10: initial viewport on every adult tab, compact lessons and real sowing.

Normal navigation is the default. --chrome selects installed Google Chrome;
--bridge is an optional restricted-environment fallback, using the same source
and the real local HTTP Range server. Animation assertions advance a test-only
frame clock, so slow screenshots and machines cannot skip transient states.
"""
import json
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from adult_test_wait import retry_geometry, wait_predicate

from playwright.sync_api import expect, sync_playwright
from test_adult_visual_browser import advance, freeze, launch, pending, thaw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from model import INITIAL, sow
from serve import Handler

OUT = ROOT / 'evidence/adult_r10'
BRIDGE = '--bridge' in sys.argv
TABS = ('play', 'learn', 'practice', 'puzzles', 'research', 'results')
VIEWPORTS = (
    ('pc', 1366, 657, False),
    ('phone', 390, 844, True),
    ('phone360', 360, 780, True),
    ('phone320', 320, 780, True),
    ('landscape', 844, 390, True),
)
RULE_URL = 'https://recreation.or.jp/WP_ORJP/wp-content/uploads/mancala_basic.pdf'


class Quiet(Handler):
    def log_message(self, *args):
        pass


class AdultHarness:
    """Also usable by other R10 evidence scripts without changing product code."""

    def __init__(self, bridge=BRIDGE):
        self.bridge = bridge
        self.errors = []
        self.requests = []
        self.server = ThreadingHTTPServer(
            ('127.0.0.1', 0), partial(Quiet, directory=str(ROOT / 'site'))
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}/'

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def boot(self, page, tab='play'):
        page.on('pageerror', lambda error: self.errors.append(str(error)))
        page.on('request', lambda request: self.requests.append(request.url))
        if not self.bridge:
            page.goto(self.url + 'adult.html' + ('#' + tab if tab else ''))
            return

        def http(path, headers):
            target = urllib.parse.urljoin(self.url, path)
            assert target.startswith(self.url), target
            self.requests.append(target)
            try:
                response = urllib.request.urlopen(
                    urllib.request.Request(target, headers=headers), timeout=10
                )
            except urllib.error.HTTPError as error:
                response = error
            with response:
                return dict(status=response.status, headers=dict(response.headers.items()),
                            body=list(response.read()))

        page.expose_function('__http', http)
        html = (ROOT / 'site/adult.html').read_text(encoding='utf-8')
        html = html.replace('<link rel="stylesheet" href="style.css">', '<style>' +
                            (ROOT / 'site/style.css').read_text(encoding='utf-8') + '</style>')
        html = html.replace('<script type="module" src="app.mjs"></script>', '')
        page.set_content(html)
        page.evaluate('''tab=>{
            if(tab)location.hash=tab;
            window.fetch=async(path,opt={})=>{
                const r=await window.__http(path,opt.headers||{});
                return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers});
            };
        }''', tab)
        code = '\n'.join(
            re.sub(r'^import .*?;\s*$', '', (ROOT / 'site' / name).read_text(encoding='utf-8'),
                   flags=re.M).replace('export ', '')
            for name in ('model.mjs', 'data.mjs', 'ai.mjs', 'config.mjs', 'app.mjs')
        )
        page.add_script_tag(content=code)

    def assert_local(self):
        assert not self.errors, self.errors
        assert all(url.startswith(self.url) or url.startswith(('about:', 'data:', 'blob:'))
                   for url in self.requests), self.requests
        assert not any('kids' in url or url.endswith('/index.html') for url in self.requests), self.requests
        assert RULE_URL not in self.requests  # The source is a link, never a fetched asset.


def go(page, tab):
    # Setting the fragment does not invoke Playwright's auto-scroll behavior.
    page.evaluate('tab=>location.hash=tab', tab)
    expect(page.locator(f'nav [data-tab="{tab}"]')).to_have_attribute('aria-current', 'page')
    page.wait_for_function('tab=>document.body.dataset.tab===tab', arg=tab)


def ring(page):
    return page.locator('.board [data-slot]').evaluate_all(
        'xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)'
    )


def rect_in_view(locator, margin=0):
    return wait_predicate(lambda: locator.evaluate('''(e,margin)=>{
        const r=e.getBoundingClientRect();
        return r.width>0&&r.height>0&&r.left>=0&&r.top>=0&&
            r.right<=innerWidth&&r.bottom+margin<=innerHeight;
    }''', margin))


@retry_geometry
def entry_geometry(page, tab):
    expect(page.locator('.board')).to_have_count(1)
    expect(page.locator('.board .pit')).to_have_count(12)
    report = page.locator('.board').evaluate('''board=>{
        const rect=e=>{const r=e.getBoundingClientRect();return {left:r.left,top:r.top,
            right:r.right,bottom:r.bottom,width:r.width,height:r.height}};
        const pits=[...board.querySelectorAll('.pit')],pr=pits.map(rect);
        const enabled=pits.filter(e=>!e.disabled),left=rect(board.querySelector('.top-goal')),
            right=rect(board.querySelector('.bottom-goal'));
        return {viewport:[innerWidth,innerHeight],scroll:[scrollX,scrollY],board:rect(board),
            header:rect(document.querySelector('.header')),nav:rect(document.querySelector('nav')),
            minWidth:Math.min(...pr.map(r=>r.width)),minHeight:Math.min(...pr.map(r=>r.height)),
            noOverflow:document.documentElement.scrollWidth<=innerWidth,pits:pr,leftGoal:left,rightGoal:right,
            enabled:enabled.length,hit:enabled.every(e=>{const r=rect(e);
                return document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2)?.closest('button')===e;})};
    }''')
    assert report['scroll'] == [0, 0], (tab, report)
    assert report['noOverflow'], (tab, report)
    assert report['board']['left'] >= 0 and report['board']['right'] <= report['viewport'][0], (tab, report)
    assert report['board']['top'] >= 0 and report['board']['bottom'] + 8 <= report['viewport'][1], (tab, report)
    assert report['minWidth'] >= 44 and report['minHeight'] >= 44, (tab, report)
    assert report['enabled'] and report['hit'], (tab, report)
    assert report['leftGoal']['right'] <= min(r['left'] for r in report['pits']), (tab, report)
    assert report['rightGoal']['left'] >= max(r['right'] for r in report['pits']), (tab, report)
    for goal in (report['leftGoal'], report['rightGoal']):
        assert goal['top'] <= min(r['top'] for r in report['pits']), (tab, report)
        assert goal['bottom'] >= max(r['bottom'] for r in report['pits']), (tab, report)
    return report


@retry_geometry
def lesson_titles(page):
    data = page.locator('.lessonsteps button').evaluate_all('''buttons=>buttons.map(button=>{
        const range=document.createRange();range.selectNodeContents(button);
        const rects=[...range.getClientRects()].filter(r=>r.width>0&&r.height>0);
        const box=button.getBoundingClientRect();
        return {text:button.textContent,lines:new Set(rects.map(r=>Math.round(r.top))).size,
            top:box.top,left:box.left,right:box.right,bottom:box.bottom,
            textFits:rects.every(r=>r.left>=box.left&&r.right<=box.right)};
    })''')
    assert len(data) == 5 and all(item['lines'] == 1 and item['textFits'] for item in data), data
    assert len({round(item['top']) for item in data}) == 1, data
    assert all(0 <= item['left'] < item['right'] <= page.viewport_size['width'] for item in data), data
    return data


def primary_controls(page, tab):
    controls = {
        'play': ('新規対局開始',),
        'practice': ('新規対局開始',),
        'learn': ('答えを見る', 'もう一度', '次のルール'),
        'puzzles': ('答えを見る', 'もう一度', '次の問題'),
        'research': ('初期盤面', '練習用の盤面'),
    }
    for title in controls[tab]:
        button = page.get_by_role('button', name=title, exact=True)
        assert rect_in_view(button), (tab, title, button.bounding_box(), page.viewport_size)
    if tab == 'research':
        assert rect_in_view(page.locator('.research-position-value')), (tab, 'current evaluation')
    status = page.locator('.lesson-panel > .status') if tab == 'learn' else page.locator('.game-stage .game-event')
    if status.count():
        assert rect_in_view(status.first), (tab, 'current result', status.first.bounding_box())


def screenshot(page, name):
    page.screenshot(path=str(OUT / (name + '.png')), full_page=False, animations='disabled')


def rule_animation(page, tag):
    freeze(page)
    page.locator('.lesson-more > summary').click()
    page.get_by_label('演出の速さ').select_option('normal')
    page.locator('.lesson-more > summary').click()
    page.evaluate('scrollTo(0,0)')
    page.locator('.board [data-slot="4"]').click()
    expect(page.locator('.board.sowing')).to_have_count(1)
    assert pending(page) == 1
    advance(page, 0)
    advance(page, 130)
    expect(page.locator('.hand-count')).to_have_attribute('data-remaining', '4')
    work = list(INITIAL[:6]) + [0] + list(INITIAL[6:]) + [0]
    work[0] = 0
    assert ring(page) == work
    advance(page, 98)
    expect(page.locator('.flying-stone.visible')).to_have_count(1)
    screenshot(page, f'{tag}_rules_sowing')
    advance(page, 97)
    for index, slot in enumerate((1, 2, 3, 4), 1):
        if index > 1:
            advance(page, 195)
        work[slot] += 1
        expect(page.locator('.hand-count')).to_have_attribute('data-remaining', str(4 - index))
        assert ring(page) == work, (index, ring(page), work)
    advance(page, 180)
    expect(page.locator('.board.sowing')).to_have_count(0)
    expect(page.locator('.status')).to_contain_text('正解')
    assert ring(page) == work and pending(page) == 0
    primary_controls(page, 'learn')
    # Wrong guesses also show the actual distribution, then retain its result.
    page.get_by_role('button', name='もう一度', exact=True).click()
    page.locator('.board [data-slot="0"]').click()
    expect(page.locator('.board.sowing')).to_have_count(1)
    advance(page, 0)
    advance(page, 2000)
    expect(page.locator('.status')).to_contain_text('そこではありません')
    assert ring(page) == work and pending(page) == 0
    primary_controls(page, 'learn')
    page.get_by_role('button', name='もう一度', exact=True).click()
    # Cancelling via a lesson change prevents the old frame from repainting it.
    page.get_by_role('button', name='答えを見る', exact=True).click()
    advance(page, 0)
    advance(page, 330)
    page.locator('.lessonsteps button').nth(2).click()
    before = ring(page)
    assert advance(page, 10000) == 0 and ring(page) == before
    expect(page.locator('.board.sowing')).to_have_count(0)
    page.get_by_role('button', name='答えを見る', exact=True).click()
    expect(page.locator('.board.sowing')).to_have_count(1)
    page.get_by_role('button', name='演出を飛ばす', exact=True).focus()
    page.get_by_role('button', name='演出を飛ばす', exact=True).press('Enter')
    expect(page.locator('.board.sowing')).to_have_count(0)
    expect(page.locator('.status')).to_contain_text('もう一度同じ人の番')
    assert pending(page) == 0
    page.locator('.lessonsteps button').first.click()
    page.locator('.lesson-more > summary').click()
    page.get_by_label('演出の速さ').select_option('instant')
    page.locator('.lesson-more > summary').click()
    page.locator('.board [data-slot="4"]').click()
    expect(page.locator('.board.sowing')).to_have_count(0)
    expect(page.locator('.status')).to_contain_text('正解')
    assert ring(page) == work and pending(page) == 0
    thaw(page)


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    harness = AdultHarness()
    metrics = []
    try:
        with sync_playwright() as playwright:
            browser = launch(playwright)
            print('Browser', browser.version, 'mode', 'bridge' if BRIDGE else 'direct', flush=True)
            for tag, width, height, touch in VIEWPORTS:
                page = browser.new_page(viewport={'width': width, 'height': height},
                                        device_scale_factor=1, is_mobile=touch, has_touch=touch,
                                        reduced_motion='reduce')
                harness.boot(page, '')
                expect(page.locator('nav [data-tab="play"]')).to_have_attribute('aria-current', 'page')
                bands = []
                for tab in TABS:
                    if tab != 'play':
                        page.evaluate('window.scrollTo(0, document.documentElement.scrollHeight)')
                        go(page, tab)
                    if tab != 'results':
                        report = entry_geometry(page, tab)
                        metrics.append(dict(name=tag, tab=tab, **report))
                        bands.append((report['header']['height'], report['nav']['height']))
                        if (width, height) in ((1366, 657), (390, 844)):
                            primary_controls(page, tab)
                        if tab == 'learn':
                            lesson_titles(page)
                            source = page.locator(f'a[href="{RULE_URL}"]')
                            expect(source).to_have_count(1)
                            expect(page.locator('body')).to_contain_text('日本レクリエーション協会')
                            expect(page.locator('body')).to_contain_text('特定の団体・製品の公式サイトではありません')
                    else:
                        expect(page.locator('#result-first')).to_have_count(1)
                        assert page.evaluate('scrollY') == 0
                        bands.append((page.locator('.header').bounding_box()['height'],
                                      page.locator('nav').bounding_box()['height']))
                    if tag in ('pc', 'phone'):
                        screenshot(page, f'{tag}_{tab}_initial')
                assert max(x[0] for x in bands) - min(x[0] for x in bands) <= 1, (tag, bands)
                assert max(x[1] for x in bands) - min(x[1] for x in bands) <= 1, (tag, bands)
                page.close()
                print(f'PASS {width}x{height}: five full boards, operable holes, six equal headers, lesson titles, scroll reset', flush=True)

            for tag, width, height, touch in (VIEWPORTS[0], VIEWPORTS[1]):
                page = browser.new_page(viewport={'width': width, 'height': height},
                                        device_scale_factor=1, is_mobile=touch, has_touch=touch)
                harness.boot(page, 'learn')
                expect(page.locator('.board')).to_have_count(1)
                rule_animation(page, tag)
                page.close()
                print(f'PASS {tag}: lesson per-stone DOM, wrong answer, reset, keyboard skip and cancellation with controlled clock', flush=True)

            page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
            harness.boot(page, 'learn')
            expect(page.locator('.board')).to_have_count(1)
            freeze(page)
            page.locator('.board [data-slot="4"]').click()
            expect(page.locator('.status')).to_contain_text('正解')
            expect(page.locator('.board.sowing')).to_have_count(0)
            child, same, last, goals = sow(INITIAL, 0)
            # The teaching board keeps the original player at the bottom.
            physical = list(child[6:]) + list(child[:6]) if not same else list(child)
            assert ring(page) == physical[:6] + [goals[0]] + physical[6:] + [goals[1]]
            assert pending(page) == 0
            thaw(page)
            page.close()
            print('PASS reduced-motion lesson: immediate final ring, no queued animation', flush=True)
            question = json.loads((ROOT / 'site/content/puzzles.json').read_text(encoding='utf-8'))['puzzles'][0]
            bad_hole = next(action['hole'] for action in question['actions'] if action['value'] == 0)
            for width, height in ((1366, 657), (390, 844)):
                page = browser.new_page(viewport={'width': width, 'height': height}, reduced_motion='reduce')
                harness.boot(page, 'practice')
                record = dict(version=1, rules='mancala-basic-48', start=question['board'],
                              initialTurn=0, human=0, moves=[])
                page.locator('#page input[type=file]').set_input_files(
                    {'name': 'practice.json', 'mimeType': 'application/json', 'buffer': json.dumps(record).encode()}
                )
                expect(page.locator('.status')).to_contain_text('読み込みました')
                before = ring(page)
                page.locator(f'.board [data-slot="{bad_hole - 1}"]').click()
                expect(page.locator('.status')).to_contain_text('勝ち筋を失う')
                assert ring(page) == before
                assert page.evaluate('scrollY') == 0
                assert rect_in_view(page.locator('.status')), ('practice result', page.viewport_size, page.locator('.status').bounding_box())
                page.close()
            print('PASS practice rejection: unchanged board and full explanation inside desktop/phone viewport', flush=True)
            harness.assert_local()
            browser.close()
            (OUT / 'viewport_metrics.json').write_text(
                json.dumps(metrics, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
            )
            print('BROWSER PASS: R10 layout, lesson motion and source-link regression', flush=True)
    finally:
        harness.close()


if __name__ == '__main__':
    run()
