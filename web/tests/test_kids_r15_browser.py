"""R15 real UI: rewards, ownership, growth, narrow boards and sticker routes.
Native mode uses the browser's own storage and modules; --bridge is for restricted hosts.
"""
from kids_visual_support import visual_check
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
    out = ROOT/'evidence/r15/screens'
    out.mkdir(parents=True, exist_ok=True)
    errors, requests = [], []
    files = ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)
    legacy = {'wins':[400,4,3,2],'sideWins':[6,8],'badges':['lesson','tip:two'],'challengeWins':[1,2],'challengeGames':[2,3],'avatar':'gem','boardTheme':'sky','stoneTheme':'mintCandy','accessory':'ribbon','sound':False,'speed':'instant','speedVersion':2,'owned':['ribbon','mintCandy']}

    def boot(p, stored):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            p.on('request', lambda r: requests.append(r.url))
            p.route('**/*', lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
            p.add_init_script(f'''(()=>{{Math.random=()=>0;if(!localStorage.getItem({json.dumps(key)}))localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(stored))})}})()''')
            p.goto(url)
            return
        def http(path, headers):
            target = urllib.parse.urljoin(url, path)
            assert target.startswith(url), target
            requests.append(target)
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

    replays=json.loads((ROOT/'tests/fixtures/r15/replays.json').read_text(encoding='utf-8'))
    def shot(p,name,full=False):
        p.screenshot(path=str(out/f'{name}.png'),full_page=full,animations='disabled')
    def star(p):return int(re.search(r'\d+',p.locator('#stars').inner_text()).group())
    def ring(p):return p.locator('.kid-pit .count').evaluate_all('xs=>xs.map(x=>+x.textContent)')
    def open_setup(p,challenge=False):
        p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click()
        expect(p.locator('#kids')).to_have_attribute('data-screen','setup')
    def game(p,scenario,reward,challenge=False):
        home(p);open_setup(p,challenge)
        p.locator(f'[data-opponent="{scenario["level"]}"]').click();p.locator(f'[data-size="{scenario["n"]}"]').click();p.locator('[data-start-side=first]').click()
        expect(p.locator(f'[data-opponent="{scenario["level"]}"] .choice-reward')).to_have_text(f'かつと ★ {reward}こ')
        before=star(p);p.get_by_role('button',name='はじめる！',exact=True).click()
        for i,step in enumerate(scenario['steps']):
            expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=20000)
            assert ring(p)==step['ring'],(scenario['n'],i,ring(p),step['ring'])
            p.locator(f'.kid-pit[data-slot="{step["hole"]}"]').click()
        expect(p.locator('.game-message')).to_contain_text(f'★ {reward}こ ゲット！',timeout=20000)
        assert ring(p)==scenario['final'] and star(p)==before+reward
    def shop(p):
        home(p);p.get_by_role('button',name='ショップ',exact=False).click();expect(p.locator('#kids')).to_have_attribute('data-screen','shop')
    def choose(p,f,v):
        b=p.locator(f'[data-{f}={v}].dress-choice');b.click();expect(b).to_have_attribute('aria-pressed','true')
    def equipped(p,selector):
        x=p.locator(selector).filter(has=p.locator('svg[data-growth="2"]')).first
        expect(x.locator('[data-clothes=apron]')).to_be_visible();expect(x.locator('[data-accessory=ribbon]')).to_be_visible()
    def narrow(p,w,h):
        p.set_viewport_size({'width':w,'height':h});home(p);p.get_by_role('button',name='すぐ あそぶ！',exact=False).click()
        expect(p.locator('.kid-pit.playable').first).to_be_enabled()
        def visual_read():
            d=p.locator('.kid-pit').evaluate_all('''xs=>xs.map(e=>{const r=e.getBoundingClientRect();return {x:r.x,right:r.right,w:r.width,h:r.height,goal:e.classList.contains('goal'),inside:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('.kid-pit')===e}})''')
            assert len(d)==14 and all(x['x']>=-.5 and x['right']<=w+.5 for x in d),d
            assert all(x['w']>=43 and x['h']>=44 for x in d if not x['goal']),d
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert all(x['inside'] for x in d),d
            return d
        d = visual_check(p, visual_read)
        shot(p,f'phone{w}_game');p.locator('[data-slot="5"]').click();expect(p.locator('[data-slot="6"] .count')).to_have_text('1');print('PASS narrow',w,d,flush=True)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},has_touch=w<500,reduced_motion='reduce',device_scale_factor=1);boot(p,legacy)
                expect(p.locator('#kids')).to_have_attribute('data-screen','home');assert star(p)==411
                open_setup(p);p.locator('[data-size="4"]').click();expect(p.locator('.choice-reward')).to_have_count(4)
                assert p.locator('.choice-reward').all_text_contents()==['かつと ★ 7こ','かつと ★ 12こ','かつと ★ 15こ','かつと ★ 56こ'];assert p.locator('.choice-wins').all_text_contents()==['かった 400かい','かった 4かい','かった 3かい','かった 2かい'];shot(p,label+'_setup',True)
                shop(p);expect(p.locator('[data-buy=royal]')).to_be_disabled();expect(p.locator('[data-buy=auroraCandy]')).to_be_disabled();expect(p.locator('#spendable-stars')).to_have_text('★ 407')
                game(p,replays[0],1);shot(p,label+'_easy_win',True);expect(p.locator('.next-opponent')).to_have_text('つぎの ともだちを えらぶ');p.locator('.next-opponent').click();expect(p.locator('#kids')).to_have_attribute('data-screen','setup')
                game(p,replays[1],56);shot(p,label+'_teacher_win',True);assert saved(p)['teacherLongWin']
                game(p,replays[0],2,True);shot(p,label+'_challenge_win',True);assert saved(p)['challengeWins']==[2,2]
                shop(p);expect(p.locator('[data-buy=royal]')).to_be_enabled();expect(p.locator('[data-buy=auroraCandy]')).to_be_enabled();shot(p,label+'_shop',True)
                for id in ['apron','cakeFood','cakeFood']:
                    p.locator(f'[data-buy={id}]').click()
                st=saved(p);assert st['paid']=={'ribbon':2,'mintCandy':2,'apron':24} and st['foodSpent']==36 and st['food']['cakeFood']==2
                p.get_by_role('button',name='きせかえへ',exact=True).click();choose(p,'clothes','apron');choose(p,'accessory','ribbon');p.get_by_role('button',name='けってい',exact=True).click()
                shop(p);p.get_by_role('button',name='たべさせる',exact=True).first.click();expect(p.locator('#kids')).to_have_attribute('data-screen','feed');shot(p,label+'_feed_before')
                p.locator('[data-feed=cakeFood]').click();expect(p.locator('.feed-result')).to_contain_text('しんかしたよ');expect(p.locator('.feed-panel svg[data-growth="2"]')).to_have_count(1);shot(p,label+'_feed_stage2')
                p.locator('[data-feed=cakeFood]').click();expect(p.locator('.feed-panel svg[data-growth="2"]')).to_have_count(1);expect(p.locator('[data-feed=cakeFood]')).to_be_disabled();shot(p,label+'_evolved')
                st=saved(p);assert st['growth']['gem']==15 and st['food']['cakeFood']==0 and st['foodSpent']==36;assert star(p)==470
                home(p);equipped(p,'.home-card');shot(p,label+'_home_evolved',True)
                p.get_by_role('button',name='きせかえ',exact=False).click();equipped(p,'.dress-preview');p.locator('.dress-preview').scroll_into_view_if_needed();shot(p,label+'_dress_evolved');p.get_by_role('button',name='けってい',exact=True).click()
                p.get_by_role('button',name='すぐ あそぶ！',exact=False).click();expect(p.locator('.kid-pit.playable').first).to_be_enabled();equipped(p,'.player');shot(p,label+'_game_evolved')
                home(p);p.get_by_role('button',name='シールちょう',exact=False).click();p.locator('[data-sticker-id=opening1]').click();expect(p.locator('#kids')).to_have_attribute('data-screen','opening-practice');expect(p.locator('h1')).to_have_text('さきの ばんの れんしゅう')
                home(p);p.get_by_role('button',name='シールちょう',exact=False).click();p.locator('[data-sticker-id=opening2]').click();expect(p.locator('#kids')).to_have_attribute('data-screen','opening-practice');expect(p.locator('h1')).to_have_text('あとの ばんの れんしゅう')
                home(p);p.get_by_role('button',name='シールちょう',exact=False).click();assert p.locator('[data-legacy-badge]').count()==0;assert 'tip:two' in saved(p)['badges']
                if w==390:
                    narrow(p,320,700);narrow(p,349,780)
                print('PASS',label,'actual wins and challenge, gated goods, historical purchase cost, gear, feeding, evolution, direct sticker routes',flush=True);p.close()
            assert not errors,errors;assert all(r.startswith(url) for r in requests),requests;b.close()
        print('PASS R15 browser; mode='+('bridge' if bridge else 'direct'),flush=True)
    finally:server.shutdown();server.server_close()

if __name__=='__main__':run()
