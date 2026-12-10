"""R14: free-board goal history, real sowing, research explanatory notes.
Native navigation by default; --bridge for restricted environments.
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, entry_geometry, go
from test_adult_visual_browser import advance, freeze, launch, pending, thaw
from model import INITIAL, sow

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r14'
BRIDGE = '--bridge' in sys.argv
DATA = json.loads((ROOT / 'site/content/research.json').read_text(encoding='utf-8'))


def expected_ring(board, goals):
    return list(board[:6]) + [goals[0]] + list(board[6:]) + [goals[1]]


def step(board, goals, hole):
    child, same, _, added = sow(board, hole)
    g = [goals[0]+added[0], goals[1]+added[1]]
    return child, g if same else g[::-1]


def ring(board):
    return board.locator('[data-number]').evaluate_all(
        'xs=>xs.sort((a,b)=>+a.dataset.number-+b.dataset.number).map(x=>+x.dataset.count)')


def check(page, position, label, geometry=True):
    pits, goals = position
    board = page.locator('.research-free-board .board')
    expect(board).not_to_have_class(re.compile('sowing'))
    expect(board.locator('.bottom-goal')).to_have_attribute('data-count', str(goals[0]))
    expect(board.locator('.top-goal')).to_have_attribute('data-count', str(goals[1]))
    assert ring(board) == expected_ring(pits, goals), (label, ring(board), position)
    # Check the reconstructed board after the asynchronous table response too.
    expect(page.locator('.research-free-actions .research-action-summary')).to_be_visible(timeout=20000)
    assert ring(board) == expected_ring(pits, goals), (label, 'after table response', ring(board))
    # One DOM snapshot verifies the actual numbers and the physical stones.
    slots = board.locator('[data-number]').evaluate_all('''xs=>xs.map(x=>[+x.dataset.count,+x.querySelector('.count').textContent,x.querySelectorAll('.pebble').length])''')
    assert len(slots)==14 and all(a==b==c for a,b,c in slots), (label,slots)
    expect(page.locator('.research-free-board .meta')).to_contain_text(f'盤上 {sum(pits)}石')
    if geometry:
        page.evaluate('scrollTo(0,0)')
        entry_geometry(page, 'research')
    print('PASS', label, 'board', sum(pits), 'goal7/14', goals, 'total', sum(ring(board)), flush=True)


def shot(page, name, target=None):
    if target is not None:
        target.evaluate('e=>e.scrollIntoView({block:"start"})')
    page.screenshot(path=str(OUT / (name + '.png')), animations='disabled')


def free_board(page, tag, animated):
    root = (INITIAL, [0,0])
    check(page, root, tag+' root')
    board = page.locator('.research-free-board .board')
    speed = page.get_by_label('演出の速さ')
    speed.select_option('normal')
    freeze(page)
    one = step(*root, 2)
    board.locator('[data-number="3"]').click()
    if animated:
        expect(board.locator('.flying-stone')).to_have_count(1)
        advance(page, 0); advance(page, 130+4*195)
        expect(board.locator('.bottom-goal')).to_have_attribute('data-count','1')
        expect(page.locator('.hand-count')).to_have_attribute('data-remaining','0')
        advance(page, 200)
    else:
        assert pending(page)==0
    check(page, one, tag+' after 3')
    assert one[1] == [1,0] and sum(one[0]) == 47
    if tag!='reduced': shot(page, tag+'_free_after3')
    two = step(*one, 5)
    board.locator('[data-number="6"]').click()
    if animated:
        advance(page,0); advance(page,130+195*5)
        expect(board.locator('.bottom-goal')).to_have_attribute('data-count','2')
        expect(board.locator('.top-goal')).to_have_attribute('data-count','0')
        page.get_by_role('button',name='演出を飛ばす',exact=True).click()
    assert pending(page)==0
    thaw(page)
    check(page,two,tag+' after 3 → 6 (turn changes)')
    assert two[1]==[0,2] and sum(two[0])==46
    expect(page.locator('.research-free-board .note').first).to_contain_text('手番が移った')
    if tag!='reduced': shot(page,tag+'_free_after3_6')
    speed.select_option('instant')
    three=step(*two,5)
    board.locator('[data-number="6"]').click()
    check(page,three,tag+' third move')
    assert all(three[1])
    undo=page.get_by_role('button',name='1手戻す',exact=True)
    for state in (two,one,root):
        undo.click();check(page,state,tag+' undo')
    expect(undo).to_be_disabled()
    board.locator('[data-number="3"]').click();check(page,one,tag+' again')
    page.get_by_role('button',name='手番を交換',exact=True).click()
    check(page,(one[0][6:]+one[0][:6],one[1][::-1]),tag+' manual exchange')
    expect(undo).to_be_disabled()
    page.locator('.board-editor [data-board-index="0"]').fill('1')
    page.get_by_role('button',name='この盤面を調べる',exact=True).click()
    edited=list(one[0][6:]+one[0][:6]);edited[0]=1
    check(page,(edited,[0,0]),tag+' edit')
    page.get_by_role('button',name='初期盤面',exact=True).click();check(page,root,tag+' reset')
    board.locator('[data-number="3"]').click();check(page,one,tag+' before sample')
    page.get_by_role('button',name='小さい表の局面',exact=True).click()
    check(page,((0,0,1,0,1,2,0,0,0,2,0,2),[0,0]),tag+' sample reset')
    expect(page.locator('.research-position-value')).to_have_text('手番側：勝ち')
    page.get_by_role('button',name='序盤の木',exact=True).click()
    tree=page.locator('.tree-view');expect(tree).to_have_attribute('data-depth','0')
    tree.locator('.board [data-number="3"]').click();expect(tree).to_have_attribute('data-depth','1')
    tree.locator('.board [data-number="6"]').click();expect(tree).to_have_attribute('data-depth','2')
    tree.get_by_role('button',name='自由盤面で調べる',exact=True).click()
    check(page,two,tag+' imported tree')
    expect(undo).to_be_disabled()
    page.get_by_role('button',name='初期盤面',exact=True).click();check(page,root,tag+' reset after import')


def notes_and_numbers(page,tag):
    go(page,'results')
    section=page.locator('#result-heuristics')
    glossary=section.locator('.result-glossary')
    expect(glossary.locator('li')).to_have_count(8)
    expect(glossary).to_contain_text('最後の石がどちらかのゴールに入る手')
    expect(glossary).to_contain_text('その手で勝って終局し、実際にはもう一度指さない場合も含みます')
    shot(page,tag+'_heuristics_definitions',glossary)
    if tag=='phone':
        shot(page,tag+'_heuristics_definition_note',glossary.locator('p.note').last)
    supplemental=section.locator('details').filter(has=page.locator('summary',has_text='割合と調べ方の補足'))
    supplemental.locator('summary').click()
    expect(supplemental).to_contain_text('指せる穴が1つしかない盤')
    expect(supplemental).to_contain_text('どの穴を選んでも勝てる盤')
    expect(supplemental).to_contain_text('勝ち手と負け手を選び分ける必要がある盤だけの割合ではありません')
    shot(page,tag+'_heuristics_supplement',supplemental)
    # All layer values: use the existing full table rendered for each heuristic.
    for source,rows in DATA['accuracy'].items():
        section.get_by_label('比べる盤の集め方').select_option(source)
        trend=section.locator('details').filter(has=page.locator('summary',has_text='石数ごとの一覧を見る'))
        if trend.get_attribute('open') is None: trend.locator('summary').click()
        for i,rule in enumerate(DATA['heuristic_rules']):
            trend.get_by_label('比較する目安').select_option(rule)
            actual=trend.locator('tbody tr').evaluate_all('rs=>rs.map(r=>[...r.cells].map(c=>c.textContent))')
            assert len(actual)==len(rows)
            for cells,row in zip(actual,rows):
                assert cells[:2]==[f'{row[0]}石',f'{row[3]:,}'], (source,cells,row)
                for a,v in zip(cells[2:4],[row[4+i][1],row[-1][0]]):
                    if v is None: assert a=='—'
                    else: assert abs(float(a.rstrip('%'))-v*100)<=0.05000001,(source,row[0],a,v)
        print('PASS',tag,source,len(rows),'layers x 8 heuristics + random',flush=True)


def imports_from_results(page, tag):
    # These routes know the owners of existing goal stones; preserve them when
    # normalizing the board to the side to move in the free-board tab.
    two = step(*step(INITIAL,[0,0],2),5)
    def choose():
        go(page,'results')
        page.locator('#result-first').get_by_role('button',name='3 → 6 先手 勝ち',exact=True).click()
        opening=page.locator('#result-opening')
        expect(opening.locator('.result-opening-view')).to_have_attribute('data-depth','2')
        return opening
    choose().get_by_role('button',name='自由盤面で調べる',exact=True).click()
    check(page,two,tag+' imported research results')
    choose().get_by_role('button',name='先手側で続きを体験',exact=True).click()
    expect(page.locator('.puzzle-stage')).to_have_attribute('data-problem-id','研究：3 → 6')
    page.get_by_role('button',name='この局面を編集する',exact=True).click()
    check(page,two,tag+' imported puzzle study')
    page.get_by_role('button',name='初期盤面',exact=True).click()
    check(page,(INITIAL,[0,0]),tag+' reset imported result')


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    harness=AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            print('Browser',browser.version,'bridge' if BRIDGE else 'direct',flush=True)
            for tag,w,h in [('pc',1366,657),('phone',390,844)]:
                page=browser.new_page(viewport={'width':w,'height':h},is_mobile=w<900,has_touch=w<900,device_scale_factor=1)
                harness.boot(page,'research')
                free_board(page,tag,True)
                notes_and_numbers(page,tag)
                imports_from_results(page,tag)
                page.close()
            page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion='reduce')
            harness.boot(page,'research');free_board(page,'reduced',False);page.close()
            browser.close()
        harness.assert_local()
        print('R14 BROWSER PASS',flush=True)
    finally:
        harness.close()


if __name__=='__main__':
    run()
