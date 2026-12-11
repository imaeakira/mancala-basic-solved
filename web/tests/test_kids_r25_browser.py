"""R25: assert actual viewport positions, not merely locator visibility.
Native mode uses a real reload in the same tab. --bridge reconstructs a new
browser document with the captured stores, when localhost navigation is blocked.
"""
from kids_visual_support import eventually_visual, visual_expect
import os
import shutil
import sys
import json
from playwright.sync_api import sync_playwright, expect
from kids_r20_support import KidsBrowser, ROOT, KEY
from test_kids_r21_browser import setup, finish, ready, ring, stars, actions
from test_kids_r24_browser import quiz_slots, tip_slots, landing
from test_kids_r20_teacher_browser import patch_table

OUT=ROOT/'evidence/r25/screens'
OUT.mkdir(parents=True,exist_ok=True)
BASE={'teacherMet':True,'sound':False,'speed':'instant','speedVersion':2}
ROUND='mancala-kids-round-v1'
SIZES=[(320,568),(568,320),(412,839),(1366,657)]

def click(p,label,exact=True):
    p.get_by_role('button',name=label,exact=exact).click()

def settle(p):
    p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')

@eventually_visual
def visible(p,selector,strict=True):
    settle(p)
    d=p.locator(selector).first.evaluate('''e=>{const r=e.getBoundingClientRect(),header=document.querySelector('.topbar').getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom,vw:innerWidth,vh:innerHeight,header:header.bottom,hit:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}}''')
    assert d['x']>=-1 and d['right']<=d['vw']+1 and d['y']>=d['header']-1 and d['bottom']<=d['vh']+1 and d['hit'],(selector,d)
    if strict:assert d['h']>=44,(selector,d)
    return d

def shot(p,label,name):
    settle(p);p.screenshot(path=str(OUT/f'{label}_{name}.png'),animations='disabled')

def practice(p,h,kind):
    h.home(p);click(p,'れんしゅう',False)
    if kind=='quiz':
        click(p,'かてる て クイズ',False);i=0;p.locator(f'[data-puzzle-index="{i}"]').click();good,bad=quiz_slots(i)
    elif kind=='count':
        click(p,'さいごは どこ？',False);p.locator('[data-count-question="0"]').click();good=landing(p);bad=(good+1)%14
    else:
        click(p,'こつ カード',False);i=next(i for i in range(7) if tip_slots(i)[1] is not None);p.locator(f'[data-tip-question="start4:{i}"]').click();good,bad=tip_slots(i)
    expect(p.locator('.kid-board')).to_be_visible();return good,bad

def answer(p,slot,correct,mobile):
    p.locator(f'[data-slot="{slot}"]').click();expect(p.locator('.game-message')).to_contain_text('せいかい' if correct else 'おしい');primary=p.locator('.answer-actions .primary-action');expect(primary).to_have_text('つぎの もんだい' if correct else 'やりなおす');expect(primary).to_be_enabled();assert primary.count()==1
    if mobile:visible(p,'.game-message',False);visible(p,'.answer-actions .primary-action')

def round_record(p):return p.evaluate('(k)=>JSON.parse(sessionStorage.getItem(k))',ROUND)

def reload_round(p,b,h,viewport):
    if not h.bridge:p.reload();return p
    # Same serialized state, fresh JS document; do not carry live JS objects.
    saved=h.saved(p);r=round_record(p);p.close();q=b.new_page(viewport=viewport,has_touch=True,reduced_motion='reduce');h.boot(q,stored=saved,round_record=r);return q

def run():
    h=KidsBrowser('--bridge' in sys.argv)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for w,height in SIZES:
                label=f'{w}x{height}';vp={'width':w,'height':height};mobile=w<=620 or (w>height and height<=520)
                p=b.new_page(viewport=vp,has_touch=True,reduced_motion='reduce');h.boot(p,stored=BASE)
                for i in range(4):visible(p,f'.home-options .home-card:nth-child({i+1})')
                shot(p,label,'home')
                if w<=620:
                    visual_expect(p, lambda: p.locator('.home-extras .home-card').evaluate_all('''xs=>xs.every(e=>{const r=e.getBoundingClientRect(),a=e.firstElementChild.getBoundingClientRect(),t=e.lastElementChild.getBoundingClientRect();return Math.abs(a.x+a.width/2-r.x-r.width/2)<2&&Math.abs(t.x+t.width/2-r.x-r.width/2)<2&&getComputedStyle(e).textAlign==='center'})'''))
                for kind in ['quiz','count','tip']:
                    good,bad=practice(p,h,kind)
                    if kind=='count':
                        # Actual hit boxes, no overlap with the neighbouring hole.
                        visual_expect(p, lambda: p.locator('.kid-board').evaluate('''e=>{const cells=[...e.children];return [6,13].every(i=>{const a=cells[i].getBoundingClientRect();return a.width>=44&&a.height>=44&&cells.every((c,j)=>{if(i===j)return true;const z=c.getBoundingClientRect();return a.right<=z.left+.1||a.left>=z.right-.1||a.bottom<=z.top+.1||a.top>=z.bottom-.1})})}'''))
                        p.locator('.kid-board').scroll_into_view_if_needed();shot(p,label,'count_goals')
                    assert bad is not None
                    answer(p,bad,False,mobile);shot(p,label,kind+'_wrong');click(p,'やりなおす');expect(p.locator('.kid-board')).to_be_visible();answer(p,good,True,mobile);shot(p,label,kind+'_right')
                    if not mobile:
                        # Keep the existing large-screen layout. A second screenshot
                        # shows the full result/action block after ordinary scrolling.
                        p.locator('.game-message').evaluate('e=>e.scrollIntoView({block:"start"})');shot(p,label,kind+'_right_detail')
                # Actual rounds with certified choices and original deterministic opponents.
                for won in [True,False]:
                    setup(p,h,3,1,'first' if won else 'second');finish(p,won)
                    visible(p,'.game-message',False);visible(p,'button.primary-action:has-text("もういっかい！")');visible(p,'button.next-opponent')
                    shot(p,label,'win' if won else 'loss');assert round_record(p) is None
                # Resume at a committed extra turn; preserve the full board and history.
                setup(p,h,0,2);ready(p);p.locator('[data-slot="4"]').click();ready(p);before=ring(p);record=round_record(p);assert record and record['position']['turn']==0 and len(record['history'])==1
                before_progress=h.saved(p);p=reload_round(p,b,h,vp);ready(p);assert ring(p)==before and round_record(p)['position']==record['position'];assert h.saved(p)==before_progress;expect(p.locator('.game-message')).to_contain_text('つづきから');shot(p,label,'reload');click(p,'ひとつ もどす');ready(p);assert ring(p)==[2]*6+[0]+[2]*6+[0];h.home(p);assert round_record(p) is None
                p=reload_round(p,b,h,vp);expect(p.locator('#kids')).to_have_attribute('data-screen','home');assert h.saved(p)==before_progress
                setup(p,h,0,1);ready(p);click(p,'ヒント');expect(p.locator('.hint-note')).to_contain_text('みどりに ひかる ところは、かてる てだよ！');assert 'もういっかいの ても さがそう' not in p.locator('.hint-note').inner_text() and 'いつも かてる わけではないよ' not in p.locator('.hint-note').inner_text();p.locator('.hint-note').scroll_into_view_if_needed();shot(p,label,'hint')
                h.home(p);p.close();print('PASS viewport, practice, results, goal targets, resume, hint',label,flush=True)
            # Quick entry, challenge, and a terminal result after actual resume.
            vp={'width':412,'height':839};p=b.new_page(viewport=vp,has_touch=True,reduced_motion='reduce');h.boot(p,stored=BASE)
            click(p,'すぐ あそぶ！',False);ready(p);p.locator('[data-slot="5"]').click();ready(p);r=round_record(p);before=ring(p);assert r['options']['quick'] and r['position']['turn']==0
            p=reload_round(p,b,h,vp);ready(p);assert ring(p)==before;h.home(p)
            setup(p,h,3,1,'first',True);ready(p);initial=round_record(p);assert initial['options']['challenge'];win=next(x for x in actions(p) if x['value']==1);p.locator(f'[data-slot="{win["hole"]-1}"]').click();ready(p);r=round_record(p);assert r['history'];before=ring(p);before_progress=h.saved(p)
            p=reload_round(p,b,h,vp);ready(p);assert ring(p)==before and round_record(p)['options']['challenge'];assert not p.get_by_role('button',name='ヒント',exact=True).count() and not p.get_by_role('button',name='ひとつ もどす',exact=True).count();assert h.saved(p)==before_progress
            finish(p,True);p.wait_for_function('document.querySelector(".active-game").dataset.analysisPending==="0"');assert round_record(p) is None;after=h.saved(p);assert after['challengeGames'][0]==before_progress.get('challengeGames',[0,0])[0]+1 and after['challengeWins'][0]==before_progress.get('challengeWins',[0,0])[0]+1
            p=reload_round(p,b,h,vp);expect(p.locator('#kids')).to_have_attribute('data-screen','home');assert h.saved(p)==after
            # A non-challenge win also clears the session; no rewards on reload.
            setup(p,h,3,1);finish(p,True);p.wait_for_function('document.querySelector(".active-game").dataset.analysisPending==="0"');after=h.saved(p);assert round_record(p) is None;p=reload_round(p,b,h,vp);expect(p.locator('#kids')).to_have_attribute('data-screen','home');assert h.saved(p)==after
            # Hint at a real immediate clearing move retains the second allowed sentence.
            setup(p,h,3,1);found=False
            for _ in range(40):
                ready(p);a=actions(p);w=next(x for x in a if x['value']==1)
                # model: winner when own side emptied by the selected sow.
                from model import sow, terminal
                board=tuple(ring(p)[:6]+ring(p)[7:13]);hole=w['hole']-1;move=sow(board,hole)
                if terminal(move[0]) is not None:
                    click(p,'ヒント');expect(p.locator('.hint-note')).to_contain_text('この ばんで ぜんぶ なくせる ても あるよ。');found=True;break
                p.locator(f'[data-slot="{hole}"]').click()
            assert found;h.home(p);p.close();print('PASS quick/challenge/normal reload and no repeated reward, retained terminal hint',flush=True)
            # Check the whole requested set of landscape phones and a 390px centered home.
            p=b.new_page(viewport={'width':390,'height':844},has_touch=True,reduced_motion='reduce');h.boot(p,stored=BASE)
            visual_expect(p, lambda: p.locator('.home-extras .home-card').evaluate_all('''xs=>xs.every(e=>{const r=e.getBoundingClientRect(),a=e.firstElementChild.getBoundingClientRect(),t=e.lastElementChild.getBoundingClientRect();return Math.abs(a.x+a.width/2-r.x-r.width/2)<2&&Math.abs(t.x+t.width/2-r.x-r.width/2)<2&&getComputedStyle(e).textAlign==='center'})'''))
            p.locator('.home-extras').scroll_into_view_if_needed();shot(p,'390x844','home_extras')
            for w,height in [(750,342),(814,380),(740,360),(863,360),(768,1024),(834,1194),(712,1138)]:
                p.set_viewport_size({'width':w,'height':height});h.home(p)
                for i in range(4):visible(p,f'.home-options .home-card:nth-child({i+1})')
            p.close();print('PASS additional phone landscape and tablet home geometry',flush=True)
            # Hold the actual table and root lookup: known 3-stone starting outcome is immediate.
            p=b.new_page(viewport={'width':412,'height':839},reduced_motion='reduce');h.boot(p,stored=BASE)
            patch_table(p,h,'''const old=target.actions;target.actions=async function(...a){await new Promise(r=>setTimeout(r,4000));return old.apply(this,a)};const lookup=target.lookup;target.lookup=async function(...a){await new Promise(r=>setTimeout(r,4000));return lookup.apply(this,a)}''')
            setup(p,h,0,3);expect(p.locator('.position-line')).to_have_attribute('data-outcome','wait',timeout=800);expect(p.locator('.position-line')).to_have_text('はじめから あいての ミスまち');assert 'しらべているよ' not in p.locator('.position-line').inner_text();p.close();print('PASS opening outcome with delayed table',flush=True)
            b.close();assert not h.errors,h.errors
    finally:h.close()

def extra_checks():
    h=KidsBrowser('--bridge' in sys.argv)
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            vp={'width':412,'height':839};p=b.new_page(viewport=vp,has_touch=True,reduced_motion='reduce');h.boot(p,stored=BASE)
            setup(p,h,3,1);ready(p)
            # Interrupt while the teacher's response is still waiting. Only the
            # completed human move should have been recorded in the checkpoint.
            patch_table(p,h,"target.actions=async()=>new Promise(()=>{});")
            p.locator('[data-slot="0"]').click();p.wait_for_function("""()=>{const r=JSON.parse(sessionStorage.getItem('mancala-kids-round-v1'));return r&&r.position.turn===1&&r.history.length===1}""")
            r=round_record(p);pos=r['position'];p=reload_round(p,b,h,vp);ready(p);after=round_record(p)
            assert after and len(after['history'])>=2 and all(after['history'][1][k]==pos[k] for k in ['board','goals','turn']);assert after['position']['turn']==0
            h.home(p);assert round_record(p) is None;p.locator('#parent').click();expect(p.locator('.parent-help')).to_contain_text('20個以下の全局面');p.close()
            print('PASS resumed opponent turn from exactly the committed position',flush=True)
            # Test the published configuration through the same rendering code;
            # only test inputs change, not config.mjs on disk or any table files.
            change=lambda s:s.replace("EARLY_BASE=''","EARLY_BASE='./early/'").replace('FALLBACK_MAX=20','FALLBACK_MAX=31').replace('FALLBACK_SPARSE_MIN=49','FALLBACK_SPARSE_MIN=44')
            p=b.new_page(viewport=vp,reduced_motion='reduce')
            if h.bridge:h.code=change(h.code)
            else:
                original=(ROOT/'site/config.mjs').read_text(encoding='utf-8')
                p.route('**/config.mjs',lambda route:route.fulfill(status=200,content_type='text/javascript',body=change(original)))
            h.boot(p,stored=BASE)
            if not h.bridge:
                # boot installs a catch-all route; specific route must be last.
                p.route('**/config.mjs',lambda route:route.fulfill(status=200,content_type='text/javascript',body=change(original)));p.reload()
            p.locator('#parent').click();help=p.locator('.parent-help');expect(help).to_contain_text('31個以下の全局面');expect(help).to_contain_text('44〜48個で、はじめの盤から実際に現れる局面');expect(help).to_contain_text('45〜48個の序盤の表にある局面');expect(help).not_to_contain_text('同梱');shot(p,'412x839','parent_public_config');p.close();b.close();assert not h.errors,h.errors
            print('PASS actual parent rendering for development and published settings',flush=True)
    finally:h.close()

if __name__=='__main__':
    if '--extra-only' not in sys.argv:run()
    extra_checks()
