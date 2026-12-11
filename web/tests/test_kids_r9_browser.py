"""R9 opening lesson, real supplied JSON and native browser (optional restricted-host bridge).
No solved table requests are permitted during the lesson. The Python model is an independent
check of the physical board, while the shipped analysis JSON is the reference for values.
"""
from kids_visual_support import eventually_visual
import base64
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
from model import sow, moves


class Quiet(Handler):
    def log_message(self, *args):
        pass


def run():
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT/'site')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    bridge = '--bridge' in sys.argv
    data = json.loads((ROOT/'site/content/kids-opening.json').read_bytes())
    errors, requests = [], []

    def boot(p):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            def route(r):
                target = r.request.url
                if target == url+'content/kids-opening.json':
                    requests.append(target)
                if not target.startswith(url) or target.startswith(url+'data/'):
                    requests.append(target)
                    r.abort()
                else:
                    r.continue_()
            p.route('**/*', route)
            p.goto(url)
            return

        def http(path, headers):
            target = urllib.parse.urljoin(url, path)
            requests.append(target)
            if not target.startswith(url) or target.startswith(url+'data/'):
                return dict(status=503, headers={}, body='')
            try:
                r = urllib.request.urlopen(urllib.request.Request(target, headers=headers), timeout=5)
            except urllib.error.HTTPError as e:
                r = e
            with r:
                return dict(status=r.status, headers=dict(r.headers.items()), body=base64.b64encode(r.read()).decode('ascii'))
        p.expose_function('__http', http)
        html = (ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">', '<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>', '')
        p.set_content(html)
        p.evaluate('''()=>{const m=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(atob(x.body),c=>c.charCodeAt(0)),{status:x.status,headers:x.headers})}}''')
        code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs'))
        p.add_script_tag(content=code)

    def menu(p):
        p.locator('#home-link').click()
        p.get_by_role('button', name='れんしゅう あそびかた・クイズ').click()
        p.get_by_role('button', name='4こずつの はじめの れんしゅう', exact=False).click()
        expect(p.locator('[data-opening-side]')).to_have_count(2)

    def shot(p, name):
        p.evaluate('scrollTo(0,0)')
        p.screenshot(path=str(ROOT/'evidence'/f'r9_{name}.png'), animations='disabled')

    def saved(p):
        return p.evaluate('JSON.parse(localStorage.getItem("mancala-kids-r3")||"{}")')

    def physical(path, learner):
        board, seat, goals = (4,)*12, 1, [0,0]
        for digit in path:
            board, same, _, delta = sow(board, int(digit)-1)
            who = int(seat != learner)
            goals[who] += delta[0]
            goals[1-who] += delta[1]
            if not same:
                seat = 3-seat
        assert list(board) == data['nodes'][path]['board'] and seat == data['nodes'][path]['seat']
        p = board if seat == learner else board[6:]+board[:6]
        return list(p[:6])+[goals[0]]+list(p[6:])+[goals[1]]

    def ring(p):
        return p.locator('.kid-pit .count').evaluate_all('xs=>xs.map(x=>Number(x.textContent))')

    def check(p, path, learner):
        expect(p.locator('.opening-step')).to_contain_text(f'5ての うち {len(path)}て')
        assert ring(p) == physical(path, learner), (path, ring(p), physical(path, learner))
        assert sum(ring(p)) == 48
        if len(path) < 5 and data['nodes'][path]['seat'] == learner:
            expect(p.get_by_role('button', name='ヒント', exact=True)).to_be_enabled()
        elif len(path) < 5:
            expect(p.locator('.opening-replies button').first).to_be_enabled()
        else:
            expect(p.locator('.game-message')).to_contain_text('できた' if 'クリア' not in p.locator('.game-message').inner_text() else 'クリア')
            expect(p.locator('.opening-copy')).to_contain_text('たいせんの とちゅう')
            assert not p.locator('.kid-pit.playable').count()
            assert not p.get_by_role('button', name='ヒント', exact=True).count()

    def hint(p, path):
        p.get_by_role('button', name='ヒント', exact=True).click()
        assert p.locator('.kid-pit.marked').evaluate_all('xs=>xs.map(x=>Number(x.dataset.slot)+1)') == data['nodes'][path]['wins']

    def play(p, path, learner, digit):
        if data['nodes'][path]['seat'] == learner:
            hint(p, path)
            p.locator(f'.kid-pit[data-slot="{int(digit)-1}"]').tap()
        else:
            p.locator(f'[data-reply="{digit}"]').click()
        check(p, path+digit, learner)
        return path+digit

    @eventually_visual
    def geometry(p):
        assert p.locator('.board-wrap').get_attribute('data-layout') == 'side'
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert p.locator('.kid-pit').evaluate_all('xs=>xs.every(x=>x.getBoundingClientRect().width>=44&&x.getBoundingClientRect().height>=44)')
        if p.viewport_size['width'] >= 850:
            for sel in ['.kid-board', '.opening-step', '.opening-controls']:
                r = p.locator(sel).bounding_box()
                assert r['y'] >= 0 and r['y']+r['height'] <= p.viewport_size['height'], (sel, r)

    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'), args=['--no-sandbox'])
            p = b.new_page(viewport={'width':1366, 'height':657}, has_touch=True, reduced_motion='reduce')
            boot(p)
            menu(p)
            shot(p, 'menu_pc')
            p.locator('[data-opening-side=first]').click()
            check(p, '', 1)
            geometry(p)
            shot(p, 'first_pc')
            p.locator('[data-slot="0"]').tap()
            expect(p.locator('.game-message')).to_contain_text('おしい')
            check(p, '', 1)
            assert p.locator('.kid-pit.marked').evaluate_all('xs=>xs.map(x=>Number(x.dataset.slot)+1)') == [3]
            assert 'opening4:1' not in saved(p).get('badges', [])
            path = play(p, '', 1, '3')
            expect(p.locator('.game-message')).to_contain_text('もういっかい')
            p.set_viewport_size({'width':390, 'height':844})
            hint(p, path)
            geometry(p)
            shot(p, 'first_phone_hint')
            path = play(p, path, 1, '5')
            shot(p, 'opponent_replies_phone')
            for digit in '112':
                path = play(p, path, 1, digit)
            assert path == '35112'
            shot(p, 'complete_phone')
            before = saved(p)
            assert before['wins'] == [0]*4 and before['badges'].count('opening4:1') == 1
            print('PASS R9 first: wrong hand rolls back, 3 -> 5, replies and exact depth 5, mobile/PC, reward not a game win')
            # Repeat using the other winning first-turn route. Continue into a normal game.
            p.get_by_role('button', name='もういちど はじめから', exact=True).click()
            check(p, '', 1)
            path = ''
            for digit in '36112':
                path = play(p, path, 1, digit)
            assert saved(p) == before
            print('PASS R9 3 -> 6, second completion does not duplicate badge')
            assert requests == [url+'content/kids-opening.json'], requests
            print('PASS R9 lesson requests only local JSON, no data table')
            p.get_by_role('button', name='ここから あそぶ！', exact=True).click()
            expect(p.locator('#kids')).to_have_attribute('data-screen', 'game')
            assert ring(p) == physical(path, 1)
            assert saved(p) == before
            print('PASS R9 continuation preserves exact 14-cell snapshot')
            # All eight genuine bad first turns, including consecutive moves.
            requests.clear()
            for index, x in enumerate(data['firstTurns']):
                if x['firstWin']:
                    continue
                path = x['path']
                p.set_viewport_size({'width':1366,'height':657} if path == '31' else {'width':390,'height':844})
                menu(p)
                p.locator('[data-opening-side=second]').click()
                for digit in path:p.locator(f'[data-reply="{digit}"]').click()
                check(p, path, 2)
                expect(p.locator('.game-message')).to_contain_text('チャンス')
                if path == '1':
                    shot(p, 'second_phone')
                hint(p, path)
                geometry(p)
                if path == '1':
                    shot(p, 'second_phone_hint')
                if path == '31':
                    shot(p, 'second_pc')
                while len(path) < 5:
                    n = data['nodes'][path]
                    digit = str(n['wins'][0] if n['seat'] == 2 else next(i+1 for i,v in enumerate(n['board'][:6]) if v))
                    path = play(p, path, 2, digit)
                if x['path'] == '31':
                    shot(p, 'second_complete_pc')
            assert saved(p)['badges'].count('opening4:2') == 1
            assert saved(p)['wins'] == [0]*4
            print('PASS R9 all eight second-player scenarios and both player orientations through depth 5')
            assert not errors, errors
            # Leave while the first-turn animation is pending. No stale page update/reward.
            menu(p)
            p.emulate_media(reduced_motion='no-preference')
            p.locator('[data-opening-side=second]').click()
            p.locator('[data-speed=slow]').click()
            p.locator('[data-reply="3"]').click()
            expect(p.locator('.flying')).to_be_visible()
            p.locator('#home-link').click()
            expect(p.locator('#kids')).to_have_attribute('data-screen','home')
            p.wait_for_timeout(100)
            assert p.locator('#kids').get_attribute('data-screen') == 'home'
            print('PASS R9 navigation cancels old opening work')
            q = b.new_page(viewport={'width':390,'height':844}, has_touch=True, reduced_motion='reduce')
            boot(q)
            q.evaluate('''()=>{const prior=window.fetch;window.fetch=(path,opt)=>String(path).endsWith("kids-opening.json")?Promise.reject(Error("test unavailable")):prior(path,opt)}''')
            q.get_by_role('button',name='れんしゅう あそびかた・クイズ').click()
            q.get_by_role('button',name='4こずつの はじめの れんしゅう',exact=False).click()
            expect(q.locator('.opening-menu')).to_contain_text('よめない')
            assert not q.locator('.kid-board').count() and not q.locator('[data-first-path]').count()
            print('PASS R9 missing local content does not claim a win')
            assert not errors, errors
            b.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    run()
