"""R12: post-loss undo through the real UI, at all requested viewports.
Use --bridge only when native local navigation is blocked.
"""
from kids_visual_support import eventually_visual
import json, os, re, shutil, sys, threading, urllib.error, urllib.parse, urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from serve import Handler
from model import sow, terminal
from webdata import Reader

class Quiet(Handler):
    def log_message(self, *args): pass


def run():
    bridge = '--bridge' in sys.argv
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT / 'site')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    out = ROOT / 'evidence' / 'r12'; out.mkdir(parents=True, exist_ok=True)
    errors, records = [], []
    files = ('model.mjs', 'data.mjs', 'ai.mjs', 'config.mjs', 'kids-core.mjs', 'kids-coach.mjs', 'kids-art.mjs', 'kids.mjs')
    code = '\n'.join(re.sub(r'^import .*?;\s*$', '', (ROOT / 'site' / n).read_text(encoding='utf-8'), flags=re.M).replace('export ', '') for n in files)

    def boot(p):
        p.on('pageerror', lambda e: errors.append(str(e)))
        if not bridge:
            p.route('**/*', lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
            p.add_init_script('Math.random=()=>0'); p.goto(url); return
        def http(path, headers):
            target = urllib.parse.urljoin(url, path); assert target.startswith(url), target
            try: r = urllib.request.urlopen(urllib.request.Request(target, headers=headers), timeout=5)
            except urllib.error.HTTPError as e: r = e
            with r: return dict(status=r.status, headers=dict(r.headers.items()), body=list(r.read()))
        p.expose_function('__http', http)
        html = (ROOT / 'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">', '<style>' + (ROOT / 'site/kids.css').read_text(encoding='utf-8') + '</style>').replace('<script type="module" src="kids.mjs"></script>', '')
        p.set_content(html)
        p.evaluate('''()=>{const m=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})};Math.random=()=>0}''')
        p.add_script_tag(content=code)

    def button(p, name): return p.get_by_role('button', name=name, exact=True)
    def ring(p): return list(map(int,p.locator('.kid-pit .count').all_text_contents()))
    def ready(p): expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
    def settle(p): p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    def shot(p,name): p.screenshot(path=str(out / f'{name}.png'), animations='disabled')
    def star(p): return p.locator('#stars').text_content()
    def stored(p): return p.evaluate('JSON.parse(localStorage.getItem("mancala-kids-r3")||"{}")')
    def begin(p, challenge=False, friend=False, n=2, side='first'):
        p.locator('#home-link').click()
        p.get_by_role('button',name='ヒントなしで ちょうせん' if challenge else 'じぶんで えらぶ',exact=False).click()
        if friend: button(p,'ふたりで あそぶ').click()
        else:
            p.locator('[data-opponent="0"]').click(); p.locator(f'[data-start-side="{side}"]').click()
        p.locator(f'[data-size="{n}"]').click(); button(p,'はじめる！').click()
        ready(p)
        # Reduced motion controls actual animation, so no scroll is needed to choose speed.
        assert p.locator('#kids').get_attribute('data-screen')=='game'

    def physical(board, turn, goals):
        b=board if turn==0 else board[6:]+board[:6]
        return list(b[:6])+[goals[0]]+list(b[6:])+[goals[1]]

    def advance(board, turn, goals, hole, friend=False):
        while True:
            board, same, _, delta=sow(board,hole)
            goals=goals[:]; goals[turn]+=delta[0]; goals[1-turn]+=delta[1]
            turn=turn if same else 1-turn
            if terminal(board) is not None or turn==0 or friend: return board,turn,goals
            hole=next(i for i in range(6) if board[i])

    def finish(p, board=None, goals=None, right=True, friend=False):
        # Check each human turn against the independent Python rule implementation.
        if board is None:
            pos=ring(p); board=tuple(pos[:6]+pos[7:13]); goals=[pos[6],pos[13]]
        turn=0; last=None; steps=0
        for _ in range(160):
            if terminal(board) is not None: break
            ready(p); assert ring(p)==physical(board,turn,goals), (ring(p),board,goals,turn)
            choices=[i for i in range(6) if board[i]]
            h=choices[-1] if right else choices[0]
            if turn==0: last=(board,turn,goals[:],h)
            p.locator(f'[data-slot="{h+7*turn}"]').tap(); steps+=1
            board,turn,goals=advance(board,turn,goals,h,friend)
        else: raise AssertionError('game did not end')
        expect(button(p,'もういっかい！')).to_be_visible(timeout=15000)
        assert ring(p)==physical(board,turn,goals)
        return (turn if terminal(board)==1 else 1-turn),last,steps

    @eventually_visual
    def target(p,b):
        settle(p)
        r=b.evaluate('''b=>{const r=b.getBoundingClientRect(),pts=[[.5,.5],[.15,.2],[.85,.2],[.15,.8],[.85,.8]];return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom,vw:innerWidth,vh:innerHeight,ok:pts.every(([x,y])=>b.contains(document.elementFromPoint(r.x+r.width*x,r.y+r.height*y)))}}''')
        assert r['x']>=-.5 and r['y']>=-.5 and r['right']<=r['vw']+.5 and r['bottom']<=r['vh']+.5 and r['w']>=44 and r['h']>=44 and r['ok'],r
        return r

    def restore(p,last,label):
        board,turn,goals,h=last
        undo=button(p,'ひとつ もどす'); expect(undo).to_have_count(1); expect(undo).to_be_enabled()
        a=target(p,undo); b=target(p,button(p,'もういっかい！'))
        # R25 brings the result into view; on compact displays this may scroll.
        assert p.locator('.game-message').is_visible()
        shot(p,label+'_loss')
        # Actual coordinate tap: locator.click could scroll and mask the original bug.
        p.touchscreen.tap(a['x']+a['w']/2,a['y']+a['h']/2)
        ready(p); expect(p.locator('.game-message')).to_contain_text('もどったよ。')
        assert ring(p)==physical(board,turn,goals),(ring(p),physical(board,turn,goals))
        assert not p.locator('.selection-action').count();assert not p.evaluate("document.documentElement.classList.contains('selection-active')")
        assert p.evaluate('scrollY===0 && document.body.scrollTop===0')
        assert not p.locator('.round-tip').is_visible(); assert p.locator('.round-tip').text_content()==''
        assert not p.locator('.end-actions button').count(); assert not button(p,'もういっかい！').count(); assert not button(p,'ふりかえり').count()
        assert not button(p,'ここから やってみる！').count(); expect(button(p,'ヒント')).to_be_enabled(); expect(button(p,'はじめから')).to_be_enabled()
        assert 'かち！' not in p.locator('.game-message').text_content(); assert not p.locator('.kid-pit.last,.kid-pit.marked,.kid-pit.source').count()
        shot(p,label+'_restored')
        records.append({'case':label,'undo':a,'rematch':b,'restored_ring':ring(p),'last_hole':h+1})
        return board,turn,goals,h

    def next_move(p,board,turn,goals,h):
        p.locator(f'[data-slot="{h}"]').tap()
        board,turn,goals=advance(board,turn,goals,h)
        if terminal(board) is None: ready(p)
        else: expect(button(p,'もういっかい！')).to_be_visible(timeout=15000)
        assert ring(p)==physical(board,turn,goals)
        return board,turn,goals

    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,h,label in [(390,844,'phone390'),(844,390,'landscape844'),(1366,657,'pc1366')]:
                p=browser.new_page(viewport={'width':w,'height':h},has_touch=True,reduced_motion='reduce');boot(p)
                begin(p);base=star(p);winner,last,steps=finish(p)
                assert winner==1 and 'まめの かち！' in p.locator('.game-message').text_content() and star(p)==base
                assert sum(last[2])>0, last
                board,turn,goals,hole=restore(p,last,label)
                # Repeating the last move reproduces the loss, then restore again.
                end,t,gs=next_move(p,board,turn,goals,hole); assert terminal(end) is not None
                assert star(p)==base;restore(p,last,label+'_repeat')
                # Prefer a different legal move if available, to prove actual play resumes.
                alternative=next((i for i,v in enumerate(board[:6]) if v and i!=hole),hole)
                next_move(p,board,turn,goals,alternative); assert not errors,errors
                print(f'PASS {label}: {steps} human moves, actual loss, visible/tappable undo and rematch, all 14 counts restored, repeat and continue',flush=True)
                p.close()
            p=browser.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');boot(p)
            # Real 24-stone game with a missed winning opening; enter the existing recap replay.
            begin(p);winner,last,_=finish(p,right=False);assert winner==0
            expect(p.locator('.active-game')).to_have_attribute('data-analysis-pending','0',timeout=90000)
            expect(p.locator('.round-tip')).to_be_hidden()
            expect(button(p,'ここから やってみる！')).to_have_count(0)
            assert not p.locator('.selection-action').count()
            assert not button(p,'ひとつ もどす').count() # hidden during win, no new button
            base=star(p);button(p,'ふりかえり').click();expect(p.locator('.review-copy')).to_contain_text('あいてが かてる てを つづけると');expect(p.locator('[data-slot="5"]')).to_have_class(re.compile(r'\bmarked\b'));expect(p.locator('[data-slot="0"]')).to_have_class(re.compile(r'\blast\b'));button(p,'ここから やってみる！').click();ready(p)
            assert ring(p)==[2]*6+[0]+[2]*6+[0]
            winner,last,_=finish(p);assert winner==1 and star(p)==base
            board,turn,goals,hole=restore(p,last,'recap_replay')
            next_move(p,board,turn,goals,hole);assert star(p)==base
            print('PASS actual recap replay loss, undo restores prior snapshot, no extra star, can play again',flush=True)
            # Real exact-table missed win, with a nonzero-goal recap snapshot.
            # Undo must clear g.recapMatch too, so a later win cannot reuse the removed mistake.
            fixture=Reader(ROOT/'site/data');begin(p,n=1);base=star(p)
            board=(1,)*12;turn=0;goals=[0,0]
            for h in [0,1,4,2]:
                assert fixture.actions(board)[[x['hole'] for x in fixture.actions(board)].index(h+1)]['value']==1
                board,turn,goals=next_move(p,board,turn,goals,h)
            assert board==(1,0,0,3,1,2,0,0,0,0,0,3) and goals==[0,2]
            values=fixture.actions(board);assert [x['hole'] for x in values if x['value']==1]==[6]
            snapshot=(board,turn,goals[:],0)
            b,t,gs=next_move(p,board,turn,goals,0);assert terminal(b) is not None and (t if terminal(b)==1 else 1-t)==1
            expect(p.locator('.round-tip')).to_contain_text('1ばんの かわりに 6ばん')
            restore(p,snapshot,'verified_mistake');assert star(p)==base
            # Choose the confirmed winning moves; all replies are actual deterministic opponent moves.
            for _ in range(40):
                if terminal(board) is not None:break
                h=next(x['hole']-1 for x in fixture.actions(board) if x['value']==1)
                board,turn,goals=next_move(p,board,turn,goals,h)
            else:raise AssertionError('winning line did not end')
            assert (turn if terminal(board)==1 else 1-turn)==0
            expect(p.locator('.game-message')).to_contain_text('きみの かち！')
            assert star(p)==f'★ {int(base.split()[-1])+1}' and not button(p,'ひとつ もどす').count()
            expect(p.locator('.round-tip h2')).to_have_text('きょうの こつ')
            assert not button(p,'ここから やってみる！').count()
            print('PASS exact-table missed win undone; next game result uses remaining history only; actual win earns exactly one star',flush=True)
            # Repeat the same loss, but enter the recap as a new replay with nonzero goals.
            begin(p,n=1);board=(1,)*12;turn=0;goals=[0,0]
            for h in [0,1,4,2,0]: board,turn,goals=next_move(p,board,turn,goals,h)
            expect(p.locator('.round-tip')).to_contain_text('1ばんの かわりに 6ばん');button(p,'ここから やってみる！').click();ready(p)
            board,turn,goals,hole=snapshot;assert ring(p)==physical(board,turn,goals)
            next_move(p,board,turn,goals,hole);restore(p,snapshot,'nonzero_recap_replay');next_move(p,board,turn,goals,5);ready(p)
            print('PASS recap replay with nonzero initial goals, loss restores exactly the replay entry and another move continues',flush=True)
            # Challenge remains no undo, including after loss and record unchanged by review.
            begin(p,challenge=True);winner,last,_=finish(p);assert winner==1
            assert not button(p,'ひとつ もどす').count();assert not p.locator('.selection-action').count();assert not p.locator('.loss-controls').count()
            assert stored(p)['challengeGames']==[1,0] and stored(p)['challengeWins']==[0,0]
            print('PASS challenge loss has no undo and exactly one separate result',flush=True)
            # Two-person game retains ordinary finish UI for either winner.
            begin(p,friend=True);winner,last,_=finish(p,friend=True)
            assert not button(p,'ひとつ もどす').count(); assert not p.locator('.selection-action').count();assert not p.locator('.loss-controls').count()
            expect(p.locator('.round-tip h2')).to_have_text('きょうの こつ')
            print('PASS two-person terminal UI unchanged; no post-terminal undo',flush=True)
            # Leaving a loss via restart, home, and review removes the fixed strip.
            for how in ('もういっかい！','home','ふりかえり'):
                begin(p);winner,last,_=finish(p);assert winner==1
                if how=='home': p.locator('#home-link').click()
                else: button(p,how).click()
                assert not p.locator('.selection-action').count() and not p.evaluate("document.documentElement.classList.contains('selection-active')")
            print('PASS all loss exit paths clear fixed action area',flush=True)
            assert not errors,errors
            (out/'geometry.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            browser.close()
    finally: server.shutdown(); server.server_close()

if __name__=='__main__': run()
