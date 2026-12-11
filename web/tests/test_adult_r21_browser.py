"""R21 UI: stable geometry, auto pacing, fixed seats, and census values.
Native navigation is the default; --bridge is for restricted runners.
"""
import json
import re
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go
from test_adult_visual_browser import launch, freeze, advance, pending, thaw
from adult_test_wait import wait_predicate
from adult_r21_support import unpack, rate, check_rule_chart, check_rules_table
from model import INITIAL, sow
from kids_r20_support import KidsBrowser
from test_kids_r20_teacher_browser import patch_table, setup

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/adult_r21'
DATA=json.loads((ROOT/'site/content/research.json').read_text(encoding='utf-8'))
BRIDGE='--bridge' in sys.argv
TABS=('play','learn','practice','puzzles','research','results')
RING='b=>[...b.querySelectorAll("[data-number]")].sort((a,b)=>+a.dataset.number-+b.dataset.number).map(x=>+x.dataset.count)'


def shot(p,name,target=None):
    p.mouse.move(0,0)
    if target is not None:target.evaluate('e=>e.scrollIntoView({block:"start",behavior:"instant"})')
    else:p.evaluate('scrollTo(0,0)')
    p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    p.screenshot(path=str(OUT/(name+'.png')),animations='disabled')


def width(p,tab):
    go(p,tab)
    selector={'puzzles':'.puzzle-host','results':'.results-host'}.get(tab,'.columns')
    loc=p.locator('#page > '+selector);expect(loc).to_be_visible()
    if tab=='puzzles':expect(p.locator('.puzzle-stage')).to_be_visible()
    if tab=='results':expect(p.locator('.result-section')).to_have_count(6)
    # Wait for the content to occupy the available content width, not an early snapshot.
    p.wait_for_function('''sel=>{const page=document.querySelector('#page'),e=page.querySelector(':scope > '+sel);if(!e)return false;const c=getComputedStyle(page),w=page.clientWidth-parseFloat(c.paddingLeft)-parseFloat(c.paddingRight);return Math.abs(e.getBoundingClientRect().width-w)<1}''',arg=selector)
    v=loc.bounding_box()['width']
    if tab=='results':
        assert wait_predicate(lambda:loc.evaluate('e=>[...e.querySelectorAll(".result-section")].every(s=>Math.abs(s.getBoundingClientRect().width-e.getBoundingClientRect().width)<1)'))
    return v


def physical(p):return p.locator('.research-free-board .board').evaluate(RING)


def check_free(p,tag):
    go(p,'research');p.get_by_label('演出の速さ').select_option('instant')
    p.get_by_role('button',name='初期盤面',exact=True).click()
    b=p.locator('.research-free-board .board');expect(b.locator('.rowlabel.bottom .seat-light')).to_have_class(re.compile('lit'))
    shot(p,tag+'_free_before')
    q,same,_,g=sow(INITIAL,0);assert not same
    expected=list(q[6:])+[g[0]]+list(q[:6])+[g[1]]
    b.locator('[data-number="1"]').click()
    expect(b.locator('.rowlabel.top .seat-light')).to_have_class(re.compile('lit'));expect(b.locator('.rowlabel.bottom .seat-light')).not_to_have_class(re.compile('lit'))
    expect(p.locator('.research-free-actions .research-action-summary')).to_be_visible();assert wait_predicate(lambda:physical(p)==expected)
    assert b.locator('.pit:enabled').evaluate_all('xs=>xs.every(x=>+x.dataset.number>=8)')
    assert p.locator('.board-editor input').evaluate_all('xs=>xs.every(x=>+x.value===+[...document.querySelectorAll(".research-free-board [data-number]")].find(y=>y.dataset.number===x.dataset.boardNumber).dataset.count)')
    expect(p.locator('#page')).not_to_contain_text('上下を入れ替えました')
    shot(p,tag+'_free_after')
    p.get_by_role('button',name='1手戻す',exact=True).click();expect(b.locator('.rowlabel.bottom .seat-light')).to_have_class(re.compile('lit'));assert wait_predicate(lambda:physical(p)==[4]*6+[0]+[4]*6+[0])


def speed(p,v):
    if p.locator('.puzzle-tools').get_attribute('open') is None:p.locator('.puzzle-tools summary').click()
    p.get_by_label('演出の速さ').select_option(v)


def start_puzzle(p,v):
    go(p,'puzzles');p.get_by_role('button',name='問題一覧',exact=True).click();p.locator('dialog [data-problem-id="L1-0005"]').click()
    expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id','L1-0005');speed(p,'instant');p.locator('.puzzle-stage .board [data-number="6"]').click()
    expect(p.get_by_role('button',name='1手進む',exact=True)).to_be_enabled();expect(p.get_by_role('button',name='最後まで自動で進める',exact=True)).to_be_enabled();speed(p,v)
    expect(p.locator('.puzzle-stage .match-meta')).to_contain_text('/ 1手')


def pace_probe(p,v,auto):
    start_puzzle(p,v)
    # Control only the automatic hand-to-hand delay; the real motion clock is separate.
    p.evaluate('''()=>{window.__timeouts=[];const native=window.setTimeout.bind(window);window.__nativeTimeout=native;window.setTimeout=(cb,ms,...args)=>ms===120?(window.__timeouts.push(()=>cb(...args)),0):native(cb,ms,...args)}''')
    freeze(p)
    p.get_by_role('button',name='最後まで自動で進める' if auto else '1手進む',exact=True).click()
    if auto:
        p.wait_for_function('window.__timeouts.length===1');p.evaluate('window.__timeouts.shift()()')
    expect(p.locator('.puzzle-stage .match-meta')).to_contain_text('/ 2手')
    snapshots=[]
    if v!='instant':
        expect(p.locator('.board.sowing')).to_have_count(1);advance(p,0)
        # L1-0005's next best hand has two stones. Compare the real clock trace.
        for dt in (100,100,100,100,100,100,100,100,100,100,100,100):
            if not pending(p):break
            advance(p,dt)
            if p.locator('.board.sowing').count():
                snapshots.append(p.locator('.hand-count').get_attribute('data-remaining'))
                assert p.evaluate('window.__timeouts.length')==0
        if pending(p):advance(p,5000)
    else:expect(p.locator('.board.sowing')).to_have_count(0)
    expect(p.locator('.board.sowing')).to_have_count(0)
    # The next auto step must not be executed until the completed board is rendered.
    if auto:
        stop=p.get_by_role('button',name='自動を止める',exact=True)
        expect(stop).to_be_visible();stop.click()
    expect(p.get_by_role('button',name='1手進む',exact=True)).to_be_enabled()
    ring=p.locator('.puzzle-stage .board').evaluate(RING)
    assert pending(p)==0;thaw(p);p.evaluate('window.setTimeout=window.__nativeTimeout;delete window.__timeouts;delete window.__nativeTimeout')
    return snapshots,ring


def interrupt_auto(p):
    start_puzzle(p,'slow');freeze(p)
    p.get_by_role('button',name='最後まで自動で進める',exact=True).click()
    expect(p.locator('.board.sowing')).to_have_count(1);advance(p,0);advance(p,200)
    p.get_by_role('button',name='自動を止める',exact=True).click()
    expect(p.locator('.board.sowing')).to_have_count(1)
    expect(p.get_by_role('button',name='自動を止める',exact=True)).to_be_disabled()
    p.get_by_role('button',name='演出を飛ばす',exact=True).click()
    expect(p.locator('.board.sowing')).to_have_count(0)
    expect(p.locator('.puzzle-stage .match-meta')).to_contain_text('/ 2手')
    expect(p.get_by_role('button',name='最後まで自動で進める',exact=True)).to_be_enabled()
    assert pending(p)==0;thaw(p)
    print('PASS stop during motion, finish/skip and resume controls',flush=True)


def child_fallback(b):
    k=KidsBrowser(BRIDGE)
    try:
        p=b.new_page(viewport={'width':412,'height':839},reduced_motion='reduce');k.boot(p,stored={'teacherMet':True,'sound':False,'speed':'instant','speedVersion':2})
        patch_table(p,k,'target.actions=async()=>{throw Error("R21 offline")};')
        setup(p,k,1,'second')
        expect(p.locator('.teacher-setup-note')).to_have_attribute('data-mode','approximate')
        if BRIDGE:expected=p.evaluate('()=>advancedSearch(Array(12).fill(1)).move.hole')
        else:expected=p.evaluate('async()=>{const {advancedSearch}=await import("./ai.mjs");return advancedSearch(Array(12).fill(1)).move.hole}')
        p.get_by_role('button',name='はじめる！',exact=True).click()
        expect(p.locator('.kid-pit.playable').first).to_be_enabled(timeout=20000)
        expect(p.locator('.teacher-note')).to_have_attribute('data-mode','approximate')
        expect(p.locator('.teacher-note')).to_contain_text('まちがえる')
        p.wait_for_function('''()=>JSON.parse(sessionStorage.getItem('mancala-kids-round-v1')||'null')?.history?.length>0''')
        rec=p.evaluate('''()=>JSON.parse(sessionStorage.getItem('mancala-kids-round-v1'))''')
        assert rec['history'][0]['turn']==1 and rec['history'][0]['hole']==expected,rec
        k.child_text(p);p.close();assert not k.errors,k.errors;print('PASS actual teacher offline move matches shared advanced search, child-friendly notice',flush=True)
    finally:k.close()


def fallback(p):
    go(p,'play');p.get_by_label('演出の速さ').select_option('instant')
    # Deliberately fail table reads for the actual opponent selection, independently of the cache.
    if BRIDGE:
        expected=p.evaluate('()=>{const h=advancedSearch(INITIAL).move.hole;Table.prototype.actions=async()=>{throw Error("R21 offline")};return h+1}')
    else:
        expected=p.evaluate('''async()=>{const a=await import('./ai.mjs'),m=await import('./model.mjs'),d=await import('./data.mjs');const h=a.advancedSearch(m.INITIAL).move.hole;d.Table.prototype.actions=async()=>{throw Error('R21 offline')};return h+1}''')
    p.get_by_label(re.compile('次の対局相手')).select_option('4');p.get_by_label(re.compile('次の自分の手番')).select_option('1');p.get_by_role('button',name='新規対局開始').click()
    expect(p.get_by_text(re.compile('相手の直前の判断：.*上級の読みで代行'))).to_be_visible(timeout=20000)
    expect(p.locator('.history span').first).to_contain_text(f'{expected+7}番')


def rules(p,tag):
    go(p,'results');expect(p.locator('.result-section h2')).to_have_count(6)
    heads=p.locator('.result-section h2').all_text_contents();assert all(re.match(rf'{i+1}[.．]',h) for i,h in enumerate(heads)),heads
    expect(p.locator('#result-heuristics .reach-choice-summary')).to_contain_text('130,544,865,161局面');expect(p.locator('#result-heuristics .reach-choice-summary')).to_contain_text('9.33%')
    shot(p,tag+'_sections');shot(p,tag+'_reachable_summary',p.locator('#result-heuristics .reach-choice-summary'))
    end=p.locator('#result-endgame');expect(end).to_be_visible();check_rule_chart(end,DATA,all_layers=False);check_rules_table(end,DATA)
    rows,total=unpack(DATA)
    def facts(r):
        C,F,U,N=r['choice_positions'],r['choice_finish_any_n'],r['choice_no_finish_unsafe_any_n'],r['all_positions']
        pairs=[(F-r['choice_immediate_any_n'],F),(r['choice_rule2_resolves_n'],U),(r['choice_rule2_still_mixed_n'],U),(r['all_finish_any_n'],N),(r['all_no_finish_unsafe_any_n'],N),(r['all_neither_n'],N),(r['all_finish_any_n']+r['all_all_unsafe_n'],N),(r['all_all_unsafe_n'],N)]
        effects=[(r['choice_'+prefix+k],C*scale) for k,scale in [('random_units60',60),('rightmost_correct_n',1)] for prefix in ('','rule1_','rules_')]+[(r['choice_safety_changed_n'],C),(r['choice_safety_gain_n'],r['choice_safety_changed_n'])]
        for sel,expected in [('.rule-limits',pairs),('.rule-effect',effects)]:
            loc=end.locator(sel+' [data-numerator]');expect(loc).to_have_count(len(expected))
            for j,(h,n) in enumerate(expected):
                item=loc.nth(j);expect(item).to_have_attribute('data-numerator',str(h));expect(item).to_have_attribute('data-denominator',str(n));expect(item.locator('.result-rate-label strong').last).to_have_text(rate(h,n))
    facts(total);shot(p,tag+'_rules_overall',end);shot(p,tag+'_rule_limits',end.locator('.rule-limits'));shot(p,tag+'_rule_effect',end.locator('.rule-effect'))
    for n in [0,8,14,20,30,48]:
        f=end.get_by_label('規則を比較する盤上の石数');f.fill(str(n));f.press('Tab');expect(end.locator('.endgame-chart')).to_have_attribute('data-layer',str(n));facts(rows[n])
    end.get_by_role('button',name='全層を表示').click();expect(end.locator('.endgame-chart')).to_have_attribute('data-layer','-1')
    examples=DATA['reach_rules']['examples'];f=end.get_by_label('具体例');expect(f.locator('option')).to_have_count(len(examples))
    for i in (0,5,17,39):
        f.select_option(str(i));board=examples[i][2];expect(end.locator('.rule-example .board .pit')).to_have_count(12)
        assert wait_predicate(lambda:end.locator('.rule-example .board').evaluate(RING)==board[:6]+[0]+board[6:]+[0])
    shot(p,tag+'_rule_examples',end.locator('.rule-example'));assert wait_predicate(lambda:p.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))


def run():
    OUT.mkdir(parents=True,exist_ok=True);h=AdultHarness(bridge=BRIDGE);metrics=[]
    try:
        with sync_playwright() as pw:
            b=launch(pw);print('browser',b.version,flush=True)
            for tag,w,ht in [('pc',1366,657),('wide',1920,900),('se',320,568),('pixel',412,839)]:
                p=b.new_page(viewport={'width':w,'height':ht},is_mobile=w<900,has_touch=w<900,device_scale_factor=1,reduced_motion='reduce');h.boot(p)
                if w>=900:
                    ws=[width(p,t) for t in TABS];assert max(ws)-min(ws)<1,ws;metrics.append({'tag':tag,'widths':dict(zip(TABS,ws))});print('PASS widths',tag,ws,flush=True)
                    if tag=='wide':p.close();continue
                go(p,'puzzles');expect(p.locator('.puzzle-stage')).to_be_visible();p.get_by_label('問題の難度').select_option('2');expect(p.locator('.puzzle-stage')).to_have_attribute('data-problem-id',re.compile('^L2-'));expect(p.locator('.match-meta')).to_contain_text('初級');shot(p,tag+'_difficulty')
                go(p,'practice');expect(p.locator('#page')).not_to_contain_text('練習の約束');go(p,'learn');expect(p.locator('.lesson-panel')).to_be_visible();expect(p.locator('#page')).not_to_contain_text('マニュアルと同じ番号です');expect(p.locator('#page')).not_to_contain_text('最後の石の番号は');expect(p.get_by_text('出典と次にできること',exact=True)).to_be_visible();expect(p.locator('.panel').filter(has_text='出典と次にできること').get_by_role('button',name='対局へ')).to_be_visible()
                if tag=='pc':
                    heights=p.locator('.learn-columns > .stack').evaluate_all('xs=>xs.map(x=>x.getBoundingClientRect().height)');metrics.append({'rule_heights':heights});print('rule heights',heights,flush=True);shot(p,tag+'_learn');p.screenshot(path=str(OUT/'pc_learn_full.png'),full_page=True,animations='disabled')
                go(p,'play');p.locator('.match-explanation summary').click();expect(p.locator('.opponent-level-guide')).to_contain_text('ランダム');expect(p.locator('.match-explanation')).to_contain_text('上級の読み');expect(p.locator('.match-explanation')).not_to_contain_text('人間の実測ではありません');shot(p,tag+'_levels',p.locator('.match-explanation'))
                check_free(p,tag);rules(p,tag);print('PASS',tag,'difficulty, free board, guide, all census facts',flush=True);p.close()
            p=b.new_page(viewport={'width':1366,'height':657},reduced_motion='no-preference');h.boot(p,'puzzles')
            for v in ('slow','normal','fast','instant'):
                a=pace_probe(p,v,False);c=pace_probe(p,v,True);assert a==c,(v,a,c);assert bool(a[0])==(v!='instant');print('PASS same pacing',v,a[0],flush=True)
            interrupt_auto(p);fallback(p);print('PASS real failed table fallback',flush=True);p.close();child_fallback(b);b.close()
        h.assert_local();(OUT/'geometry.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('R21 BROWSER PASS',flush=True)
    finally:h.close()

if __name__=='__main__':run()
