"""R4 regression plus R5 behavior in Chromium. The R4 forced-side / 48-stone blocking assertions are intentionally superseded. --bridge uses real local HTTP via the test adapter.
Run without --bridge on a normal host to check native module loading and storage.
"""
from kids_visual_support import eventually_visual, visual_expect
import json, os, re, shutil, sys, threading, urllib.request, urllib.error, urllib.parse, subprocess
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from serve import Handler
from model import sow,terminal
from webdata import Reader
class Quiet(Handler):
    def log_message(self,*args):pass

def run():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')));threading.Thread(target=server.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{server.server_port}/';bridge='--bridge' in sys.argv;errors=[];fixture=Reader(ROOT/'site/data')
    def boot(p,shared=None):
        p.on('pageerror',lambda e:errors.append(str(e)))
        if not bridge:
            p.add_init_script("""if(!localStorage.getItem('mancala-kids-r3'))localStorage.setItem('mancala-kids-r3',JSON.stringify({teacherMet:true}))""");p.goto(url);return
        def http(path,headers):
            target=urllib.parse.urljoin(url,path);assert target.startswith(url),target
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
            except urllib.error.HTTPError as e:r=e
            with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
        p.expose_function('__http',http)
        html=(ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
        p.set_content(html);p.evaluate('''saved=>{const m=new Map(Object.entries(saved));Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,String(v))},configurable:true});window.__store=m;window.fetch=async(path,opt={})=>{const x=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(x.body),{status:x.status,headers:x.headers})}}''',shared or {"mancala-kids-r3":json.dumps({"teacherMet":True})})
        code='\n'.join(re.sub(r'^import .*?;\s*$', '',(ROOT/'site'/n).read_text(encoding='utf-8'),flags=re.M).replace('export ','') for n in ('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs'));p.add_script_tag(content=code)
    def home(p):p.locator('#home-link').click()
    def start(p,n=2,level=0,friend=False,side="first",random_value=None):
        home(p);p.get_by_role('button',name='じぶんで えらぶ ともだち・たまの かず・ばん').click();p.locator(f'[data-opponent="{level}"]').click();p.locator(f'[data-size="{n}"]').click()
        if friend:p.get_by_role('button',name='ふたりで あそぶ',exact=True).click()
        else:p.locator(f'[data-start-side="{side}"]').click()
        if random_value is not None:p.evaluate(f'Math.random=()=>{random_value}')
        p.get_by_role('button',name='はじめる！').click()
    def stars(p):return int(p.locator('#stars').text_content().split()[-1])
    def mark(p):return sorted(int(x) for x in p.locator('.kid-pit.marked').evaluate_all('(xs)=>xs.map(x=>x.dataset.slot)'))
    def ring(p):return [int(p.locator(f'.kid-pit[data-slot="{i}"] .count').text_content()) for i in range(14)]
    def shot(p,name,anim='disabled'):p.screenshot(path=str(ROOT/'evidence'/f'r6_regression_r5_{name}.png'),full_page=True,animations=anim)
    def choose(p,h):p.locator(f'.kid-pit[data-slot="{h}"]').tap()
    def speed(p):p.locator('[data-speed="instant"]').click()
    def open_book(p):home(p);p.get_by_role('button',name='シールちょう こつを あつめよう').click()
    def open_tips(p):home(p);p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();p.get_by_role('button',name='こつ カード',exact=False).click()
    @eventually_visual
    def check_layout(p):assert p.evaluate('document.documentElement.scrollWidth <= innerWidth');assert p.locator('.kid-pit:not(.goal)').evaluate_all('xs=>xs.every(x=>x.getBoundingClientRect().width>=44 && x.getBoundingClientRect().height>=44)');assert p.locator('.goal-label').evaluate_all('xs=>xs.every(x=>getComputedStyle(x).writingMode===(innerWidth<=359?"vertical-rl":"horizontal-tb"))')
    try:
      with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox']);p=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce');boot(p)
        expect(p.locator('#sound')).to_have_text('おと あり');p.locator('#sound').click();expect(p.locator('#sound')).to_have_text('おと なし');p.locator('#sound').click();expect(p.locator('#sound')).to_have_text('おと あり');assert p.evaluate('matchMedia("(prefers-reduced-motion: reduce)").matches');print('PASS sound default / visible toggle / reduced motion')
        # Known initial sides even without remote data. Teacher is NOT advertised as exact when remote is missing.
        for n in [1,2]:
            start(p,n,0);expect(p.locator('.kid-pit.playable')).to_have_count(6);assert ring(p)==[n]*6+[0]+[n]*6+[0];speed(p)
        start(p,3,3,side="second");expect(p.locator('.kid-board')).to_be_visible();expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000);assert ring(p)!=[3]*6+[0]+[3]*6+[0];assert p.locator('.kid-pit.playable').evaluate_all('xs=>xs.every(x=>Number(x.dataset.slot)<6)');expect(p.locator('.teacher-note')).to_contain_text('こたえを よめない');print('PASS explicitly selected 12/24 first, 36 second, teacher offline disclosure')
        start(p,4,3);expect(p.locator('.kid-board')).to_be_visible();expect(p.locator('.position-line')).to_have_attribute('data-outcome','win');assert ring(p)==[4]*6+[0]+[4]*6+[0];print('PASS 48 begins even when exact value unavailable')
        # R13 replaces the retired rule/short-length cards with five 48-stone cards.
        # Retain the reward, retry, exact hint, and repeat/no-extra-star checks.
        cards=json.loads((ROOT/'site/content/kids-tips.json').read_text(encoding='utf-8'))['cards']
        for tip,questions in cards.items():
            open_tips(p);base=stars(p);p.locator(f'[data-tip="{tip}"]').click();expect(p.locator('.kid-board')).to_be_visible();check_layout(p)
            for i,q in enumerate(questions):
                expect(p.locator('.kid-board')).to_be_visible();speed(p);p.get_by_role('button',name='ヒント',exact=True).click();assert mark(p)==q['wins']
                if 'bad' in q:
                    choose(p,q['bad']);expect(p.locator('.game-message')).to_contain_text('おしい');p.get_by_role('button',name='やりなおす',exact=True).click();expect(p.locator(f'[data-slot="{q["wins"][0]}"]')).to_be_enabled();assert stars(p)==base+i
                choose(p,q['wins'][0]);expect(p.locator('.game-message')).to_contain_text('せいかい')
                if i+1<len(questions):p.get_by_role('button',name='つぎの もんだい').click()
            expect(p.locator('.game-message')).to_contain_text('ゲット');assert stars(p)==base+len(questions);shot(p,f'tip_{tip}')
            p.get_by_role('button',name='シールちょうへ').click();expect(p.locator(f'[data-tip="{tip}"]')).to_contain_text('ゲット')
        base=stars(p);p.locator('[data-tip="start4"]').click()
        for i,q in enumerate(cards['start4']):
            expect(p.locator('.kid-board')).to_be_visible();speed(p);choose(p,q['wins'][0]);expect(p.locator('.game-message')).to_contain_text('せいかい');p.get_by_role('button',name='つぎの もんだい' if i+1<len(cards['start4']) else 'シールちょうへ').click()
        assert stars(p)==base;print('PASS five 48-stone tip cards, exact hints, retry, one-time reward')
        # R20 retires the daily screen while preserving old daily badges/stars.
        saved=p.evaluate('JSON.parse(localStorage.getItem("mancala-kids-r3"))');saved['badges'].append('daily:2026-12-09');base=stars(p)
        if bridge:
            replacement=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');boot(replacement,{'mancala-kids-r3':json.dumps(saved,ensure_ascii=False)});p.close();p=replacement
        else:
            p.evaluate('x=>localStorage.setItem("mancala-kids-r3",JSON.stringify(x))',saved);p.reload()
        assert stars(p)==base+1;assert not p.get_by_role('button',name='きょうの もんだい',exact=False).count()
        for _ in range(2):
            home(p);p.get_by_role('button',name='れんしゅう あそびかた・クイズ').click();assert not p.get_by_role('button',name='きょうの もんだい',exact=False).count();p.get_by_role('button',name='かてる て クイズ',exact=False).click();p.locator('[data-puzzle-index="0"]').click();expect(p.locator('.kid-board')).to_be_visible();r=ring(p);a=fixture.actions(tuple(r[:6]+r[7:13]));wins=[x['hole']-1 for x in a if x['value']==1];p.get_by_role('button',name='ヒント',exact=True).click();assert mark(p)==wins;choose(p,wins[0]);expect(p.locator('.game-message')).to_contain_text('せいかい');assert stars(p)==base+2
        assert 'daily:2026-12-09' in p.evaluate('JSON.parse(localStorage.getItem("mancala-kids-r3")).badges');print('PASS retired daily record retained, numbered quiz exact hints and one-time reward')
        # Human-vs-human: both sets of holes, bonus and terminal checked against independent Python rules.
        start(p,1,friend=True);speed(p);base=stars(p);board=(1,)*12;turn=0;goals=[0,0];seen=set()
        for _ in range(120):
            if terminal(board) is not None:break
            expect(p.locator('.kid-pit.playable').first).to_be_enabled();seen.add(turn);physical=list(board if turn==0 else board[6:]+board[:6]);assert ring(p)==physical[:6]+[goals[0]]+physical[6:]+[goals[1]];h=next(i for i in range(6) if board[i]);enabled=p.locator('.kid-pit.playable').evaluate_all('xs=>xs.map(x=>Number(x.dataset.slot))');assert sorted(enabled)==[i+7*turn for i in range(6) if board[i]];choose(p,h+7*turn);board,same,_,g=sow(board,h);goals[turn]+=g[0];goals[1-turn]+=g[1];turn=turn if same else 1-turn
        else:raise AssertionError('friend game failed to terminate')
        expect(p.locator('.game-message')).to_contain_text('の かち');winner=turn if terminal(board)==1 else 1-turn;expect(p.locator('.game-message')).to_contain_text('さきの ばん' if winner==0 else 'あとの ばん');assert seen=={0,1};assert stars(p)==base;shot(p,'friend_end');print('PASS two people, both orientations, exact board and winner, no bot reward')
        # Actual 24-stone game: first bad opening is known, review restores that exact board.
        p.emulate_media(reduced_motion='no-preference');start(p,2,0);speed(p);p.evaluate('Math.random=()=>0');base=stars(p)
        for _ in range(100):
            if p.get_by_role('button',name='もういっかい！').count():break
            expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=12000);p.locator('.kid-pit.playable').first.tap()
        else:raise AssertionError('game did not end')
        expect(p.locator('.game-message')).to_contain_text('きみの かち');assert stars(p)==base+3;expect(p.locator('.celebration .confetti')).to_have_count(18);expect(p.locator('.sticker-reward svg[data-sticker=friend0]')).to_have_count(1);expect(p.locator('.sticker-reward svg[data-sticker=first]')).to_have_count(1);p.wait_for_timeout(180);shot(p,'win_celebration','allow');p.emulate_media(reduced_motion='reduce');p.get_by_role('button',name='ふりかえり',exact=True).click();expect(p.locator('h1')).to_have_text('たいせんの ふりかえり');assert mark(p)==[5];assert p.locator('.kid-pit.last').get_attribute('data-slot')=='0';assert ring(p)==[2]*6+[0]+[2]*6+[0];shot(p,'review');p.get_by_role('button',name='ここから やってみる！').click();expect(p.locator('.kid-pit.playable')).to_have_count(6);assert ring(p)==[2]*6+[0]+[2]*6+[0];p.get_by_role('button',name='ヒント',exact=True).click();expect(p.locator('.hint-note')).to_contain_text('かてる て');assert mark(p)==[5];print('PASS real-game review known bad -> winning hole -> exact snapshot')
        # Use a natural reachable path to an exact, all-losing position; purple != green.
        start(p,2,0);speed(p);p.evaluate('Math.random=()=>0');seq=[3,0,1,4,5,3,2,0,1,2,3,4,1,0,1,5,2,5,4,3,5,4,0,4,0,5,1,2,4,3]
        if bridge:p.evaluate('const original=table.actions.bind(table);let fail=true;table.actions=async p=>{if(fail&&p.join(",")==="0,0,0,0,1,2,0,0,0,3,1,0"){fail=false;return moves(p).map(m=>({...m,value:null}))}return original(p)};void 0')
        for h in seq:expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000);choose(p,h)
        expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000);r=ring(p);assert r[:6]+r[7:13]==[0,0,0,0,1,2,0,0,0,3,1,0]
        if bridge:
            p.get_by_role('button',name='ヒント',exact=True).click();expect(p.locator('.hint-note')).to_contain_text('わからない');assert p.locator('.board-wrap.rule-hint').count()==1 and not p.locator('.board-wrap.resist').count();print('PASS unavailable hint retried on the same position')
        p.get_by_role('button',name='ヒント',exact=True).click();expect(p.locator('.hint-note')).to_contain_text('むらさき');assert mark(p)==[4];assert p.locator('.board-wrap.resist').count()==1;shot(p,'resist');print('PASS exact all-losing reachable position, purple resistance with smallest reply count')
        saved_stars=stars(p)
        if bridge:
            saved=p.evaluate('Object.fromEntries(window.__store)');q=b.new_page(viewport={'width':820,'height':1180},reduced_motion='reduce');boot(q,saved)
        else:p.reload();q=p
        expect(q.locator('#stars')).to_have_text(f'★ {saved_stars}');open_book(q);assert q.locator('.tip-card.earned').count()==5;shot(q,'tablet_book');print('PASS sticker readback')
        for width,height,name in [(320,640,'narrow'),(390,844,'phone'),(820,1180,'tablet'),(1280,900,'desktop')]:
            x=b.new_page(viewport={'width':width,'height':height},device_scale_factor=1,reduced_motion='reduce');boot(x);visual_expect(x, lambda: x.evaluate('document.documentElement.scrollWidth <= innerWidth'));shot(x,f'{name}_home');start(x,2,0);expect(x.locator('.kid-board')).to_be_visible();check_layout(x);shot(x,f'{name}_game');x.close()
        # R5: both starting sides for every size. The upper board moves first for second.
        x=b.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True,reduced_motion='reduce');boot(x)
        for n in [1,2,3,4]:
            for side in ['first','second']:
                start(x,n,0,side=side,random_value=0);speed(x)
                expect(x.locator('.opening-note')).to_contain_text('じぶんから' if side=='first' else 'あいてから')
                expect(x.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
                assert x.locator('.kid-pit.playable').evaluate_all('xs=>xs.every(x=>Number(x.dataset.slot)<6)')
                assert (ring(x)==[n]*6+[0]+[n]*6+[0])==(side=='first')
                if side=='second':expect(x.locator('.game-message')).to_contain_text('まめは 8ばんから')
        print('PASS all 8 side/length selections, physical bottom and opponent move')
        for value,side in [(0,'じぶんから'),(.999,'あいてから')]:
            start(x,2,0,side='random',random_value=value);expect(x.locator('.opening-note')).to_contain_text(side+'（じゃんけん）');expect(x.locator('.kid-pit.playable').first).to_be_enabled(timeout=15000)
        print('PASS random start both results')
        start(x,3,3,side='first');expect(x.locator('.position-line')).to_have_attribute('data-outcome','teacher-loss');expect(x.locator('.teacher-note')).to_contain_text('こたえを よめない');assert ring(x)==[3]*6+[0]+[3]*6+[0];shot(x,'losing_teacher_phone')
        print('PASS 36 first against teacher: conditional loss and practice, not blocked')
        # Use a real 24-stone match (second player, bot always chooses first legal hole).
        start(x,2,0,side='second',random_value=0);speed(x);base=stars(x);seq=[0,1,0,3,5,4,1,5,2,3,4,5,0,1,2,3,0,4,2,0,5,3,4,1,3,4,5,2,3,4,5]
        for i,h in enumerate(seq):
            expect(x.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000);choose(x,h)
            if i==28:
                expect(x.locator('.kid-pit.playable').first).to_be_enabled(timeout=10000)
                r=ring(x);pboard=tuple(r[:6]+r[7:13]);assert pboard==(0,0,0,0,1,0,0,0,0,2,2,0)
                expect(x.locator('.position-line')).to_contain_text('チャンス！',timeout=10000)
                x.get_by_role('button',name='ヒント',exact=True).click();expect(x.locator('.hint-note')).to_contain_text('かてる て');assert mark(x)==[4]==[a['hole']-1 for a in fixture.actions(pboard) if a['value']==1];shot(x,'chance_phone')
        expect(x.locator('.game-message')).to_contain_text('あとから でも かてたね');assert stars(x)==base+3;assert x.locator('.game-message .confetti').count()==0;assert x.locator('.message-wrap > .celebration[aria-hidden=true] .confetti').count()==18;shot(x,'second_win_phone');open_book(x);expect(x.locator('.side-records')).to_contain_text('あとから でも かてた！1かい')
        if bridge:
            saved=x.evaluate('Object.fromEntries(window.__store)');r=b.new_page(has_touch=True,reduced_motion="reduce");boot(r,saved)
        else:x.reload();r=x
        open_book(r);expect(r.locator('.side-records')).to_contain_text('あとから でも かてた！1かい');print('PASS real second-player win, exact chance/hint, one star, accessible celebration, side sticker readback')
        base=stars(r);open_tips(r);r.locator('[data-tip="guard"]').click()
        for i,q in enumerate(cards['guard']):
            expect(r.locator('.kid-board')).to_be_visible();speed(r);r.get_by_role('button',name='ヒント',exact=True).click();assert mark(r)==q['wins'];choose(r,q['bad']);expect(r.locator('.game-message')).to_contain_text('おしい');r.get_by_role('button',name='やりなおす',exact=True).click();expect(r.locator(f'[data-slot="{q["wins"][0]}"]')).to_be_enabled();choose(r,q['wins'][0]);expect(r.locator('.game-message')).to_contain_text('せいかい')
            if i+1<len(cards['guard']):r.get_by_role('button',name='つぎの もんだい').click()
        assert stars(r)==base+len(cards['guard']);shot(r,'tip_guard');print('PASS actual 48-stone guard exercises and retry')
        # Pictures of the actual setup and a theoretical losing side at requested viewports.
        for width,height,name in [(390,844,'phone'),(820,1180,'tablet'),(1280,900,'desktop')]:
            q=b.new_page(viewport={'width':width,'height':height},device_scale_factor=1,reduced_motion='reduce');boot(q);q.get_by_role('button',name='じぶんで えらぶ ともだち・たまの かず・ばん').click();q.locator('[data-opponent="3"]').click();q.locator('[data-size="3"]').click();q.locator('[data-start-side="first"]').click();visual_expect(q, lambda: q.locator('.side-choice').evaluate_all('xs=>xs.every(x=>x.getBoundingClientRect().height>=44)'));visual_expect(q, lambda: q.evaluate('document.documentElement.scrollWidth<=innerWidth'));shot(q,f'{name}_setup');q.get_by_role('button',name='はじめる！').click();expect(q.locator('.opening-note')).to_be_hidden();expect(q.locator('.position-line')).to_have_attribute('data-outcome','teacher-loss');expect(q.locator('.teacher-note')).to_contain_text('こたえを よめない');check_layout(q);visual_expect(q, lambda: q.locator('#parent').evaluate('x=>getComputedStyle(x).boxShadow')=='none');visual_expect(q, lambda: q.locator('.kid-pit:not(.goal) .marble').first.evaluate('x=>x.getBoundingClientRect().width')>=17);shot(q,f'{name}_losing_side');q.close()
        print('PASS setup and losing-side screenshots at 390/820/1280, no footer ghost border, large candy stones')
        # Actual production SVGs, separate evidence sheet (not a published page).
        script="""import {seedSVG,KID_GUIDE,KID_CAST,KID_ME} from './site/kids-art.mjs';const moods=['happy','think','joy','oops','cheer'],names=['いつも','かんがえ中','よろこぶ','おしい','おうえん'];const tile=(c,m,label)=>`<div class='tile'>${seedSVG(c,m)}<strong>${label}</strong></div>`;console.log(`<meta charset=utf-8><style>body{font:20px system-ui;color:#35465b;background:linear-gradient(140deg,#e4f7fc,#f8eafa);padding:28px}h1{font-size:32px}h2{font-size:23px}.row{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}.tile{border:1px solid #d8d6e6;background:#fffdfb;border-radius:20px;text-align:center;padding:12px}.tile svg{width:100%;max-width:150px;display:block;margin:auto}</style><h1>マンカラの もり・キャラクター</h1><h2>しずくの 表情</h2><div class=row>${moods.map((m,i)=>tile(KID_GUIDE,m,names[i])).join('')}</div><h2>もりの なかまたち</h2><div class=row>${[...KID_CAST,KID_ME].map(c=>tile(c,'happy',c.name)).join('')}</div>`);"""
        html=subprocess.check_output(['node','--input-type=module','-e',script],cwd=ROOT).decode('utf-8');(ROOT/'evidence/r5_character_sheet.html').write_text(html,encoding='utf-8');x=b.new_page(viewport={'width':1280,'height':780});x.set_content(html);shot(x,'character_sheet');x.close();assert not errors,errors;print('PASS 320/390/820/1280 layouts and original expression sheet; no page errors');b.close()
    finally:server.shutdown();server.server_close()
if __name__=='__main__':run()
