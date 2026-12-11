"""R16: actual mistake continuations, both balances, and player expressions.
Run without --bridge on normal Chrome; --bridge uses the same UI with local HTTP forwarding.
"""
from kids_visual_support import visual_expect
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
from model import sow, terminal, moves
from webdata import Reader


class Quiet(Handler):
    def log_message(self, *args):
        pass


def run():
    bridge = '--bridge' in sys.argv
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT/'site')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    key = 'mancala-kids-r3'
    out = ROOT/'evidence/r16/screens'
    out.mkdir(parents=True, exist_ok=True)
    files = ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT/'site'/n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)
    tips = json.loads((ROOT/'site/content/kids-tips.json').read_text(encoding='utf-8'))['cards']
    rewards = json.loads((ROOT/'tests/fixtures/r16/rewards.json').read_text(encoding='utf-8'))
    replays = json.loads((ROOT/'tests/fixtures/r15/replays.json').read_text(encoding='utf-8'))
    legacy = {'wins':[20,1,0,0],'bonusStars':279,'owned':['ribbon','apron'],'paid':{'ribbon':2,'apron':24},'foodSpent':36,'food':{'cakeFood':2},'avatar':'gem','growth':{'gem':3},'accessory':'ribbon','clothes':'apron','speedVersion':2,'speed':'instant','sound':False}
    reader = Reader(ROOT/'site/data')
    errors=[]

    def boot(p, offline=False):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            p.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url) and not (offline and '/data/' in r.request.url) else r.abort())
            p.add_init_script(f'''(()=>{{Math.random=()=>0;if(!localStorage.getItem({json.dumps(key)}))localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(legacy))})}})()''')
            p.goto(url)
        else:
            def http(path, headers):
                target=urllib.parse.urljoin(url,path)
                assert target.startswith(url),target
                if offline and '/data/' in target:
                    return dict(status=503,headers={},body=[])
                try:
                    r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
                except urllib.error.HTTPError as e:
                    r=e
                with r:
                    return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
            p.expose_function('__http',http)
            html=(ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
            p.set_content(html)
            p.evaluate('''([key,stored])=>{const m=new Map([[key,JSON.stringify(stored)]]);Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''',[key,legacy])
            p.add_script_tag(content=code)
        expect(p.locator('#kids')).to_have_attribute('data-screen','home')

    def button(p,label): return p.get_by_role('button',name=label,exact=True)
    def home(p): p.locator('#home-link').click();expect(p.locator('#kids')).to_have_attribute('data-screen','home')
    def saved(p): return p.evaluate('(key)=>JSON.parse(localStorage.getItem(key))',key)
    def shot(p,label,full=False):
        p.screenshot(path=str(out/f'{label}.png'),full_page=full,animations='disabled')
    def physical(board,turn,goals):
        b=board if turn==0 else board[6:]+board[:6]
        return list(b[:6])+[goals[0]]+list(b[6:])+[goals[1]]
    def ring(p):return p.locator('.kid-pit .count').evaluate_all('xs=>xs.map(x=>+x.textContent)')
    def ready(p):expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
    def choose(p,h):p.locator(f'.kid-pit[data-slot="{h}"]').click()
    def faces(p,top,bottom):
        expect(p.locator('.player .mascot').nth(0)).to_have_attribute('data-mood',top)
        expect(p.locator('.player .mascot').nth(1)).to_have_attribute('data-mood',bottom)
    def begin(p,tip='trap'):
        home(p);p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();p.get_by_role('button',name='こつ カード',exact=False).click();p.locator(f'[data-tip="{tip}"]').click();ready(p)
    def advance(board,turn,goals,h):
        b,same,_,delta=sow(board,h);g=goals[:];g[turn]+=delta[0];g[1-turn]+=delta[1]
        return b,turn if same else 1-turn,g
    def expected_reply(board):
        a=reader.actions(board);win=[x['hole']-1 for x in a if x['value']==1];assert win
        return next((h for h in win if terminal(sow(board,h)[0]) is not None),win[0])
    def begin_game(p,n=1,level=0,challenge=False):
        home(p);p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click();p.locator(f'[data-size="{n}"]').click();p.locator(f'[data-opponent="{level}"]').click();p.locator('[data-start-side=first]').click();button(p,'はじめる！').click();ready(p)
    def check_gear(p):
        x=p.locator('.player').nth(1);assert x.locator('svg [data-accessory=ribbon]').count()==1;assert x.locator('svg [data-clothes=apron]').count()==1
        return x.locator('[data-accessory=ribbon], [data-clothes=apron]').evaluate_all('xs=>xs.map(x=>x.outerHTML)')
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone390'),(1366,657,'pc1366')]:
                p=b.new_page(viewport={'width':w,'height':h},has_touch=w<500,reduced_motion='reduce',device_scale_factor=1);boot(p)
                # Actual trap: wrong extra turn -> free child moves -> certified opponent win.
                q=tips['trap'][0];begin(p);original=tuple(q['board']);goals=q['goals'];base=saved(p);assert ring(p)==physical(original,0,goals)
                choose(p,q['bad']);expect(p.locator('.game-message')).to_contain_text('おしい！');board,turn,g=advance(original,0,goals,q['bad']);assert ring(p)==physical(board,turn,g);assert turn==0
                shot(p,label+'_tip_offer');button(p,'この ての さきを ためす').click();ready(p);expect(p.locator('.game-message')).to_contain_text('もういっかい！');faces(p,'happy','joy');shot(p,label+'_tip_begin')
                count=0
                while terminal(board) is None:
                    assert turn==0;ready(p);assert ring(p)==physical(board,turn,g)
                    h0=next(i for i,*_ in moves(board));choose(p,h0);board,turn,g=advance(board,turn,g,h0)
                    while terminal(board) is None and turn==1:
                        ai=expected_reply(board);board,turn,g=advance(board,turn,g,ai);count+=1
                    if terminal(board) is None:
                        ready(p);assert ring(p)==physical(board,turn,g);shot(p,label+'_tip_middle')
                expect(p.locator('.game-message')).to_contain_text('あいての かち。');assert count>=2;assert ring(p)==physical(board,turn,g);faces(p,'joy','oops');assert saved(p)==base;shot(p,label+'_tip_end')
                button(p,'やりなおす').click();ready(p);assert ring(p)==physical(original,0,goals);shot(p,label+'_tip_retry');choose(p,q['wins'][0]);expect(p.locator('.game-message')).to_contain_text('せいかい');assert saved(p)['tipProgress']['trap']==[0];assert saved(p)['wins']==base['wins'];assert int(p.locator('#stars').inner_text().split()[-1])==301
                # Reward table is displayed for each length and each mode.
                for challenge,k in [(False,'rewards'),(True,'challengeRewards')]:
                    home(p);p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click()
                    for n,row in enumerate(rewards[k],1):
                        p.locator(f'[data-size="{n}"]').click();assert p.locator('.choice-reward').all_text_contents()==[f'かつと ★ {v}こ' if i<3 or n!=3 else '' for i,v in enumerate(row)]
                        if n==2:shot(p,label+('_challenge_setup' if challenge else '_setup'),True)
                # Explicit balances remain correct after purchases and feeding; header is cumulative.
                home(p);p.get_by_role('button',name='ショップ',exact=False).click();expect(p.locator('.topbar .star-caption').first).to_have_text('あつめた');expect(p.locator('#stars')).to_have_text('★ 301');expect(p.locator('#spendable-stars')).to_have_text('★ 239');shot(p,label+'_shop')
                p.locator('[data-buy=berryFood]').click();expect(p.locator('#spendable-stars')).to_have_text('★ 236');expect(p.locator('#stars')).to_have_text('★ 301')
                p.get_by_role('button',name='たべさせる',exact=True).first.click();expect(p.locator('#spendable-stars')).to_have_text('★ 236');expect(p.locator('#stars')).to_have_text('★ 301');shot(p,label+'_feed');p.locator('[data-feed=berryFood]').click();expect(p.locator('#spendable-stars')).to_have_text('★ 236');expect(p.locator('#stars')).to_have_text('★ 301')
                # Actual normal match: thinking, own extra turn, loss, then undo.
                begin_game(p);faces(p,'happy','think');gear=check_gear(p);shot(p,label+'_thinking_self');choose(p,5);ready(p);faces(p,'happy','joy');assert check_gear(p)==gear;shot(p,label+'_again')
                begin_game(p);gear=check_gear(p)
                for h0 in [0,1,3,2,0]:ready(p);choose(p,h0)
                expect(p.locator('.game-message')).to_contain_text('まめの かち！');faces(p,'joy','oops');assert check_gear(p)==gear;shot(p,label+'_loss');button(p,'ひとつ もどす').click();ready(p);faces(p,'happy','think');assert check_gear(p)==gear
                # Winning deterministic actual match, not an injected state.
                begin_game(p);scenario=replays[0]
                for step in scenario['steps']:
                    ready(p);assert ring(p)==step['ring'];choose(p,step['hole'])
                expect(p.locator('.game-message')).to_contain_text('きみの かち！');faces(p,'oops','joy');assert ring(p)==scenario['final'];assert check_gear(p)==gear;visual_expect(p, lambda: p.locator('.player .mascot[data-mood=joy]').evaluate('x=>getComputedStyle(x).animationName')=='none');shot(p,label+'_win')
                # Slow speed makes the computer's real thinking state observable.
                home(p);p.emulate_media(reduced_motion='no-preference');p.get_by_role('button',name='じぶんで えらぶ',exact=False).click();p.locator('[data-size="4"]').click();p.locator('[data-start-side=second]').click();p.evaluate("""()=>{window.__thinkSeen=false;new MutationObserver(()=>{const x=document.querySelectorAll('.player .mascot');if(x.length===2&&x[0].dataset.mood==='think'&&x[1].dataset.mood==='happy')window.__thinkSeen=true}).observe(document.querySelector('#kids'),{subtree:true,childList:true,attributes:true,attributeFilter:['data-mood']})}""");button(p,'はじめる！').click();p.wait_for_function('window.__thinkSeen');shot(p,label+'_thinking_opponent');p.emulate_media(reduced_motion='reduce');home(p)
                print('PASS',label,'wrong extra-turn experience, independent table replies, retry/no reward, both balances, all reward labels, actual game moods/gear',flush=True);p.close()
            # No solved data: child still chooses the extra-turn move, but the computer must not guess.
            p=b.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');boot(p,offline=True);begin(p);q=tips['trap'][0];choose(p,q['bad']);button(p,'この ての さきを ためす').click();ready(p);choose(p,2)
            expect(p.locator('.game-message')).to_contain_text('まだ わからないよ');assert not p.locator('.kid-pit.playable').count();assert saved(p)==legacy;button(p,'やりなおす').click();ready(p);assert ring(p)==physical(tuple(q['board']),0,q['goals']);print('PASS offline: no approximate reply, retry restores problem',flush=True)
            p.close();assert not errors,errors;b.close()
        print('PASS R16 browser; mode='+('bridge' if bridge else 'direct'),flush=True)
    finally:server.shutdown();server.server_close()


if __name__=='__main__':run()
