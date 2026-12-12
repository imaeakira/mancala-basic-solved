"""R17 mobile targets, persistent board, reload/resume and committed-state replay.

Normal navigation (and real localStorage) by default. --bridge is for restricted
local navigation environments: a storage double is transferred to a fresh page.
No production test hooks are added. --chrome selects installed Google Chrome.
"""
import json
import sys
from pathlib import Path
from adult_test_wait import retry_geometry, wait_predicate
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go, entry_geometry
from test_adult_visual_browser import launch, freeze, advance, pending

from adult_r27_support import install_fixture_route, position_fixture, match_select
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r17'
BRIDGE = '--bridge' in sys.argv
KEY = 'mancala-adult-match-v1'
from model import INITIAL, sow, terminal

SIZES = [('se_portrait',320,568,True),('se_landscape',568,320,True),
         ('iphone13_landscape',750,342,True),('pixel7',412,839,True),
         ('galaxy_landscape',740,360,True),('phone390',390,844,True),
         ('phone360',360,780,True),('phone320',320,780,True),
         ('landscape844',844,390,True),('ipad_mini',768,1024,True),
         ('tablet712',712,1138,True),('pc',1366,657,False)]
SHOTS = {'se_portrait','se_landscape','iphone13_landscape','pixel7','pc'}


def boot(harness,page,tab='play',saved=None,settings=None):
    if BRIDGE:
        page.evaluate('''([key,saved,settings])=>{
            const data=new Map(saved===null?[]:[[key,saved]]);if(settings!==null)data.set('mancala-adult-game-settings-v1',settings);
            Object.defineProperty(window,'localStorage',{configurable:true,value:{getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,String(v)),removeItem:k=>data.delete(k)}});
            Math.random=()=>0;
        }''',[KEY,saved,settings])
    install_fixture_route(page)
    harness.boot(page,tab)


def shot(page,name,target=None):
    if target is not None:
        target.evaluate('e=>e.scrollIntoView({block:"center"})')
    page.screenshot(path=str(OUT/(name+'.png')),animations='disabled')


def hit(locator,all_points=False):
    return locator.evaluate('''(e,all)=>{const r=e.getBoundingClientRect(),points=all?[[r.left+3,r.top+3],[r.right-3,r.top+3],[r.left+3,r.bottom-3],[r.right-3,r.bottom-3],[r.x+r.width/2,r.y+r.height/2]]:[[r.x+r.width/2,r.y+r.height/2]];return points.every(([x,y])=>{const t=document.elementFromPoint(x,y);return t===e||e.contains(t)})}''',all_points)


@retry_geometry
def targets(locator,check_hit=True):
    rects=locator.evaluate_all('''xs=>xs.map(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,text:e.getAttribute('aria-label')||e.textContent}})''')
    assert rects and all(r['w']>=43.99 and r['h']>=43.99 for r in rects),rects
    for i,a in enumerate(rects):
        for b in rects[i+1:]:
            assert min(a['x']+a['w'],b['x']+b['w'])-max(a['x'],b['x'])<=0.1 or min(a['y']+a['h'],b['y']+b['h'])-max(a['y'],b['y'])<=0.1,(a,b)
    if check_hit:
        for e in locator.all():
            e.scroll_into_view_if_needed();assert hit(e),e.bounding_box()
    return [round(min(r['w'] for r in rects),2),round(min(r['h'] for r in rects),2)]


def ring(page):
    return page.locator('.board [data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')


def model_ring(board,turn,goals):
    return list(board[:6])+[goals[turn]]+list(board[6:])+[goals[1-turn]]


def settled(page):
    expect(page.locator('.board')).to_be_visible()
    expect(page.locator('#coverage')).not_to_have_text('表を確認中…')
    expect(page.locator('.board.sowing')).to_have_count(0)


def mobile_geometry(h,browser):
    metrics=[]
    for tag,w,ht,touch in SIZES:
        page=browser.new_page(viewport={'width':w,'height':ht},is_mobile=touch,has_touch=touch,device_scale_factor=1,reduced_motion='reduce')
        boot(h,page);settled(page);page.evaluate('scrollTo(0,0)')
        own=page.locator('.board .pit[data-player="0"]');expect(own).to_have_count(6)
        play=own.evaluate_all('''xs=>xs.map(e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,bottom:r.bottom,right:r.right,hit:document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('button')===e}})''')
        assert page.evaluate('scrollY')==0 and all(r['x']>=0 and r['y']>=0 and r['right']<=w and r['bottom']<=ht and r['hit'] for r in play),(tag,play)
        assert min(r['w'] for r in play)>=44 and min(r['h'] for r in play)>=44,(tag,play)
        if tag in SHOTS:shot(page,tag+'_play_initial')
        if tag in {'pc','phone390','phone360','phone320','landscape844'}:entry_geometry(page,'play')
        own.nth(2).tap() if touch else own.nth(2).click()
        expect(page.locator('.game-event')).to_contain_text('もう一度自分の番');assert ring(page)==model_ring(sow(INITIAL,2)[0],0,[1,0])
        if tag in SHOTS:
            # Capture a restored ordinary match at every requested screen size.
            # Only the bridge needs a replacement page and a storage double.
            if BRIDGE:
                raw=page.evaluate('key=>localStorage.getItem(key)',KEY)
                assert json.loads(raw)['moves']==[3]
                page.close()
                page=browser.new_page(viewport={'width':w,'height':ht},is_mobile=touch,has_touch=touch,device_scale_factor=1,reduced_motion='reduce')
                boot(h,page,saved=raw)
            else:
                page.reload()
            settled(page)
            expect(page.locator('.game-event')).to_have_text('途中の対局を再開')
            assert ring(page)==model_ring(sow(INITIAL,2)[0],0,[1,0])
            expect(page.locator('.history span')).to_have_count(1)
            page.evaluate('scrollTo(0,0)');shot(page,tag+'_play_resumed')
        go(page,'puzzles');expect(page.locator('.puzzle-stage')).to_be_visible();page.evaluate('scrollTo(0,0)')
        difficulty=page.locator('.puzzle-selection select');expect(difficulty).to_be_visible()
        assert wait_predicate(lambda: hit(difficulty,True)),(tag,difficulty.bounding_box())
        assert page.locator('.puzzle-selection').evaluate('''e=>{const a=e.getBoundingClientRect(),b=document.querySelector('.puzzle-stage').getBoundingClientRect();return Math.min(a.right,b.right)-Math.max(a.left,b.left)<=0.1||Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)<=0.1}'''),tag
        if touch and w<=900:assert float(difficulty.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)'))>=16,(tag,difficulty.evaluate('e=>getComputedStyle(e).fontSize'))
        if tag in {'se_landscape','iphone13_landscape','galaxy_landscape','landscape844','pixel7','pc'}:shot(page,tag+'_puzzle')
        if touch:
            quiz=targets(page.locator('.puzzle-navigation button,.puzzle-commands button'))
            difficulty.select_option('2');expect(difficulty).to_have_value('2')
        else:quiz=None
        go(page,'learn');page.get_by_role('button',name='2. 自分のゴール',exact=True).click()
        expect(page.locator('.lesson-panel > .status')).to_contain_text('最後の石')
        goal_targets=page.locator('.lesson-goal-answer:visible')
        if touch and goal_targets.count():
            goals=targets(goal_targets);assert goal_targets.count()==2
            # The expanded answer controls are independent of the narrow pits/goals.
            assert goal_targets.evaluate_all('''xs=>xs.every(e=>{const a=e.getBoundingClientRect();return [...document.querySelectorAll('.board .pit')].every(p=>{const b=p.getBoundingClientRect();return Math.min(a.right,b.right)-Math.max(a.left,b.left)<=0.1||Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)<=0.1})})''')
            if tag in SHOTS:shot(page,tag+'_lesson',page.locator('.lesson-stage'))
            page.get_by_role('button',name='7番のゴールを答える',exact=True).tap()
        else:
            goals=targets(page.locator('.lesson-stage .goal'))
            if tag in SHOTS:shot(page,tag+'_lesson',page.locator('.lesson-stage'))
            page.locator('.lesson-stage .bottom-goal').click()
        expect(page.locator('.lesson-panel > .status')).to_contain_text('正解！')
        go(page,'research');expect(page.locator('.board-editor input')).to_have_count(12)
        editor=targets(page.locator('.board-editor input')) if touch else None
        if touch:assert page.locator('.board-editor input').evaluate_all('xs=>xs.every(e=>parseFloat(getComputedStyle(e).fontSize)>=16)'),tag
        if tag in SHOTS:shot(page,tag+'_editor',page.locator('.board-editor'))
        page.wait_for_function('document.documentElement.scrollWidth<=innerWidth+1')
        metrics.append({'tag':tag,'size':[w,ht],'own_bottom':round(max(r['bottom'] for r in play),2),'own_min':[round(min(r['w'] for r in play),2),round(min(r['h'] for r in play),2)],'quiz_target_min':quiz,'goal_target_min':goals,'editor_min':editor})
        page.close();print('PASS',tag,metrics[-1],flush=True)
    (OUT/'geometry.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf-8')


def resume_tests(h,browser):
    ctx=browser.new_context(viewport={'width':412,'height':839},is_mobile=True,has_touch=True,device_scale_factor=1)
    ctx.add_init_script('Math.random=()=>0')
    page=ctx.new_page();boot(h,page);settled(page)
    def saved(p):
        raw=p.evaluate('key=>localStorage.getItem(key)',KEY);return json.loads(raw) if raw else None
    def reload(p,reduced=False):
        raw=p.evaluate('key=>localStorage.getItem(key)',KEY)
        prefs=p.evaluate("localStorage.getItem('mancala-adult-game-settings-v1')")
        if BRIDGE:
            p.close();p=ctx.new_page()
            if reduced:p.emulate_media(reduced_motion='reduce')
            boot(h,p,saved=raw,settings=prefs)
        else:
            if reduced:p.emulate_media(reduced_motion='reduce')
            p.reload()
        expect(p.locator('.board')).to_be_visible();return p
    # Verify identical physical node identity before lift, at end and after the
    # opponent; the captured frame clock does not rely on timing/polling.
    match_select(page,'対局相手','1');page.get_by_role('button',name='新規対局開始',exact=True).click()
    page.locator('.match-explanation summary').click();assert page.locator('.match-explanation').get_attribute('open') is not None
    page.evaluate('window.__sameBoard=document.querySelector(".board");window.__samePits=[...document.querySelectorAll(".board .pit")];window.__samePanel=document.querySelector(".match-explanation")')
    freeze(page);page.locator('.board [data-slot="2"]').tap();expect(page.locator('.board.sowing')).to_have_count(1)
    assert page.evaluate('window.__sameBoard===document.querySelector(".board")&&window.__samePits.every((e,i)=>e===document.querySelectorAll(".board .pit")[i])')
    assert saved(page)['moves']==[3] and saved(page)['level']==1
    advance(page,0);advance(page,10000);expect(page.locator('.board.sowing')).to_have_count(0)
    assert page.evaluate('window.__sameBoard===document.querySelector(".board")&&window.__samePanel===document.querySelector(".match-explanation")&&window.__samePits.every((e,i)=>e===document.querySelectorAll(".board .pit")[i])')
    assert page.locator('.match-explanation').get_attribute('open') is not None
    after3=ring(page);assert after3==model_ring(sow(INITIAL,2)[0],0,[1,0]);assert pending(page)==0
    page=reload(page);expect(page.locator('.game-event')).to_have_text('途中の対局を再開');assert ring(page)==after3
    expect(page.get_by_label('対局相手')).to_have_value('1');expect(page.get_by_label('対局相手')).to_have_attribute('aria-label','次の対局相手（今：初級）')
    expect(page.locator('.history span')).to_have_count(1);page.evaluate('scrollTo(0,0)');shot(page,'pixel7_resumed')
    page.get_by_role('button',name='1手戻す',exact=True).click();assert saved(page)['moves']==[];assert ring(page)==model_ring(INITIAL,0,[0,0]);page=reload(page);assert ring(page)==model_ring(INITIAL,0,[0,0]);expect(page.get_by_label('対局相手')).to_have_value('1')
    # New game clears previous record. A committed move during the visual
    # flight is restored once, not replayed as a new move.
    match_select(page,'対局相手','0');page.get_by_role('button',name='新規対局開始',exact=True).click();assert saved(page) is None
    freeze(page);page.locator('.board [data-slot="2"]').tap();advance(page,0);advance(page,200);expect(page.locator('.board.sowing')).to_have_count(1);assert saved(page)['moves']==[3]
    page=reload(page);assert ring(page)==after3;expect(page.locator('.history span')).to_have_count(1)
    # Commit a pass, reload before AI response; resume exactly one legal AI
    # sequence from the committed position. Force deterministic level-0 RNG.
    freeze(page);page.locator('.board [data-slot="5"]').tap();assert saved(page)['moves']==[3,6]
    board=list(INITIAL);turn=0;goals=[0,0];path=[2,5]
    for hole in path:
        board,same,_,delta=sow(board,hole);board=list(board);goals[turn]+=delta[0];goals[1-turn]+=delta[1];turn=turn if same else 1-turn
    assert turn==1
    while turn!=0 and terminal(board) is None:
        hole=next(i for i in range(6) if board[i]);path.append(hole);board,same,_,delta=sow(board,hole);board=list(board);goals[turn]+=delta[0];goals[1-turn]+=delta[1];turn=turn if same else 1-turn
    page=reload(page,reduced=True);expect(page.locator('.history span')).to_have_count(len(path),timeout=15000)
    assert ring(page)==model_ring(board,turn,goals);assert saved(page)['moves']==[h+1 for h in path]
    page.get_by_role('button',name='新規対局開始',exact=True).click();assert saved(page) is None;page=reload(page);assert ring(page)==model_ring(INITIAL,0,[0,0]);expect(page.locator('.history span')).to_have_count(0)
    # Resume imported start, including human=1 and initialTurn=1, and clear
    # record on terminal commit even if the page reloads before animation ends.
    fixture={'version':1,'rules':'mancala-basic-48','start':[0,0,0,0,0,1,1,0,0,0,0,0],'initialTurn':1,'human':1,'moves':[]}
    position_fixture(page,fixture)
    assert saved(page)['start']==fixture['start'];page=reload(page,reduced=True);assert ring(page)==model_ring(fixture['start'],1,[0,0]);expect(page.get_by_label('自分の手番')).to_have_attribute('aria-label','次の自分の手番（今：後手）');expect(page.get_by_label('自分の手番')).to_have_value('0')
    page.locator('.board [data-slot="5"]').tap();expect(page.locator('.game-stage.finished')).to_be_visible();assert saved(page) is None
    page=reload(page,reduced=True);assert ring(page)==model_ring(INITIAL,0,[0,0]);expect(page.locator('.history span')).to_have_count(0)
    # Training does not overwrite ordinary match state.
    page.locator('.board [data-slot="2"]').tap();old=saved(page);go(page,'practice');page.get_by_role('button',name='新規対局開始',exact=True).click();assert saved(page)==old
    go(page,'play');assert ring(page)==after3
    ctx.close();print('PASS board identity, open details, committed animation reload, undo, opponent resume, new game and terminal clear, imported initial state, separate training',flush=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True);h=AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            browser=launch(pw);print('Browser',browser.version,'bridge' if BRIDGE else 'native',flush=True)
            mobile_geometry(h,browser);resume_tests(h,browser);h.assert_local();browser.close()
    finally:h.close()

if __name__=='__main__':main()
