"""R12: official physical numbering across boards, text, lessons and opening paths.
Normal page navigation is the default; --bridge is the optional restricted fallback.
"""
import json
import re
import sys
from pathlib import Path
from adult_test_wait import retry_geometry

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go
from test_adult_visual_browser import advance, freeze, launch, pending, thaw

from adult_r27_support import open_match_settings
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r12'
BRIDGE = '--bridge' in sys.argv


def shot(page, name):
    page.screenshot(path=str(OUT / (name + '.png')), full_page=False, animations='disabled')


@retry_geometry
def board_numbers(board, bottom=0):
    report = board.evaluate('''(board,bottom)=>{
      const rect=e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom}};
      const byPlayer=player=>[...board.querySelectorAll('.pit[data-player="'+player+'"]')]
        .sort((a,b)=>rect(a).left-rect(b).left)
        .map(e=>({number:+e.dataset.number,hole:+e.dataset.hole,rect:rect(e),name:e.dataset.name,num:e.querySelector('.num').textContent}));
      const top=byPlayer(1-bottom),near=byPlayer(bottom);
      const left=board.querySelector('.top-goal'),right=board.querySelector('.bottom-goal');
      return {top,near,left:{number:+left.dataset.number,name:left.dataset.name,text:left.querySelector('.goal-number').textContent,rect:rect(left)},
        right:{number:+right.dataset.number,name:right.dataset.name,text:right.querySelector('.goal-number').textContent,rect:rect(right)}};
    }''', bottom)
    assert [x['number'] for x in report['near']] == [1, 2, 3, 4, 5, 6], report
    assert [x['number'] for x in report['top']] == [13, 12, 11, 10, 9, 8], report
    assert report['left']['number'] == 14 and report['left']['text'] == '14', report
    assert report['right']['number'] == 7 and report['right']['text'] == '7', report
    assert report['left']['rect']['right'] <= min(x['rect']['left'] for x in report['top'] + report['near']), report
    assert report['right']['rect']['left'] >= max(x['rect']['right'] for x in report['top'] + report['near']), report
    assert max(x['rect']['top'] for x in report['top']) < min(x['rect']['top'] for x in report['near']), report
    assert all(x['num'] == str(x['number']) and str(x['number']) in x['name'] for x in report['top'] + report['near']), report
    return report


def ring(board):
    return board.locator('[data-slot]').evaluate_all(
        'xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')


@retry_geometry
def editor_numbers(page):
    report = page.locator('.board-editor').evaluate('''e=>{
      const order=selector=>[...e.querySelectorAll(selector)].sort((a,b)=>a.getBoundingClientRect().left-b.getBoundingClientRect().left).map(x=>+x.dataset.boardNumber);
      return {top:order('.edit-top input'),bottom:order('.edit-bottom input'),
        left:e.querySelector('.edit-goal-14').textContent.trim(),right:e.querySelector('.edit-goal-7').textContent.trim()};
    }''')
    assert report == {'top':[13,12,11,10,9,8], 'bottom':[1,2,3,4,5,6], 'left':'14ゴール', 'right':'7ゴール'}, report


def match_views(harness, browser, width, height, tag, mobile):
    page = browser.new_page(viewport={'width':width,'height':height}, is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
    harness.boot(page, 'play')
    expect(page.locator('#coverage')).to_be_hidden();expect(page.locator('#coverage')).to_have_text('')
    board = page.locator('.game-stage .board')
    board_numbers(board, 0)
    shot(page, tag + '_game_first')
    # First-player legal move labels use 1..6, matching the bottom row.
    page.get_by_role('button', name='ヒントを表示', exact=True).click()
    expect(page.locator('.actions .action strong')).to_have_count(6)
    assert page.locator('.actions .action strong').all_text_contents() == [f'穴{i}番' for i in range(1,7)]
    # Do not let the opponent's timer run during the second-seat orientation check.
    page.evaluate('''()=>{const native=window.setTimeout;window.setTimeout=(fn,ms,...args)=>ms===180?0:native(fn,ms,...args)}''')
    open_match_settings(page)
    page.locator('.match-controls select').nth(0).select_option('1')
    page.get_by_role('button', name='新規対局開始', exact=True).click()
    board = page.locator('.game-stage .board')
    board_numbers(board, 1)
    shot(page, tag + '_game_second')
    page.get_by_role('button', name='ヒントを表示', exact=True).click()
    expect(page.locator('.actions .action strong')).to_have_count(6)
    assert page.locator('.actions .action strong').all_text_contents() == [f'穴{i}番' for i in range(8,14)]
    page.close()
    print('PASS', tag, 'first/second seat board and candidate numbers')


def lesson_views(harness, browser, width, height, tag, mobile):
    page = browser.new_page(viewport={'width':width,'height':height}, is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
    harness.boot(page, 'learn')
    board = page.locator('.lesson-stage .board')
    board_numbers(board, 0)
    expect(page.locator('.lessonrule')).to_contain_text('1番の穴')
    shot(page, tag + '_rule_question')
    page.locator('.lesson-more > summary').click()
    page.get_by_label('演出の速さ').select_option('normal')
    freeze(page)
    # The answer target is the physical 5番 hole; the lesson move starts at 1番.
    page.locator('.lesson-stage .board [data-slot="4"]').click()
    expect(page.locator('.lesson-stage .board.sowing')).to_have_count(1)
    assert pending(page) == 1
    advance(page, 0)
    advance(page, 350)
    expect(page.locator('.hand-count')).to_have_attribute('data-remaining', '3')
    page.get_by_role('button', name='演出を飛ばす', exact=True).click()
    expect(page.locator('.lesson-panel > .status')).to_contain_text('正解！')
    expect(page.locator('.lesson-panel > .status')).to_contain_text('5番（自分の穴）')
    board_numbers(page.locator('.lesson-stage .board'), 0)
    shot(page, tag + '_rule_answer')
    assert pending(page) == 0
    # The third lesson ends in the opponent's goal, officially 14番.
    page.get_by_role('button', name='3. 相手のゴール', exact=True).click()
    expect(page.locator('.lesson-stage .board [data-slot="5"]')).to_have_attribute('data-count', '8')
    page.locator('.lesson-stage .board [data-slot="13"]').click()
    expect(page.locator('.lesson-stage .board.sowing')).to_have_count(1)
    page.get_by_role('button', name='演出を飛ばす', exact=True).click()
    expect(page.locator('.lesson-panel > .status')).to_contain_text('14番（相手のゴール）')
    thaw(page)
    page.close()
    print('PASS', tag, 'rule answer destination 5 and opponent goal 14')


def research_views(harness, browser, width, height, tag, mobile):
    page = browser.new_page(viewport={'width':width,'height':height}, is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
    harness.boot(page, 'research')
    board = page.locator('.board').first
    board_numbers(board, 0)
    editor_numbers(page)
    shot(page, tag + '_research_free')
    page.locator('.board-editor').scroll_into_view_if_needed()
    shot(page, tag + '_research_free_editor')
    page.evaluate('scrollTo(0,0)')

    page.locator('nav [data-tab=results]').click()
    tree = page.locator('.result-opening-view')
    tree.get_by_label('探索範囲').select_option('all')
    tree.get_by_role('button',name='範囲を切り替える').click()
    expect(tree.locator('.board')).to_be_visible(timeout=20000)
    board = tree.locator('.board')
    board_numbers(board, 0)
    shot(page, tag + '_research_tree')
    # First player chooses 1; after the pass, the second player's legal choices
    # must be numbered 8..13 and the physical board must remain fixed.
    tree.get_by_label('演出の速さ').select_option('normal')
    freeze(page)
    before = ring(board)
    tree.locator('.result-branch[data-number="1"]').click()
    expect(tree.locator('.board.sowing')).to_have_count(1)
    advance(page, 0)
    advance(page, 230)
    assert ring(board) != before
    shot(page, tag + '_research_tree_sowing_first')
    tree.get_by_role('button', name='演出を飛ばす', exact=True).click()
    expect(tree).to_have_attribute('data-depth','1')
    board = tree.locator('.board')
    board_numbers(board, 0)
    expect(tree.locator('.result-branch[data-number]')).to_have_count(6)
    assert tree.locator('.result-branch[data-number]').evaluate_all('xs=>xs.map(x=>+x.dataset.number).sort((a,b)=>a-b)') == [8,9,10,11,12,13]
    before = ring(board)
    tree.locator('.result-branch[data-number="8"]').click()
    expect(tree.locator('.board.sowing')).to_have_count(1)
    advance(page, 0)
    advance(page, 170)
    shot(page, tag + '_research_tree_sowing_second')
    tree.get_by_role('button', name='演出を飛ばす', exact=True).click()
    expect(tree).to_have_attribute('data-depth','2')
    board = tree.locator('.board')
    board_numbers(board, 0)
    expect(tree.locator('.result-path')).to_contain_text('1 → 8')
    shot(page, tag + '_research_tree_final')
    assert ring(board) != before
    assert pending(page) == 0
    thaw(page)
    page.close()
    print('PASS', tag, 'research free/editor order, opening tree numbering, sowing and final board')


def result_views(harness, browser, width, height, tag, mobile):
    page = browser.new_page(viewport={'width':width,'height':height}, is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
    harness.boot(page, 'results')
    first = page.locator('#result-first')
    expect(first.locator('.result-first-choice')).to_have_count(10, timeout=20000)
    # Initial legal choice 1 is a first-player move; the reply is numbered 8.
    page.evaluate('scrollTo(0,0)')
    shot(page, tag + '_results_opening_paths')
    first.locator('.result-first-choice[data-path="1"]').click()
    opening = page.locator('#result-opening .result-opening-view')
    expect(opening.locator('.board')).to_be_visible(timeout=20000)
    board = opening.locator('.board')
    board_numbers(board, 0)
    expect(opening.locator('.result-path')).to_contain_text('1')
    expect(opening.locator('.result-branch[data-number]')).to_have_count(6)
    assert opening.locator('.result-branch[data-number]').evaluate_all('xs=>xs.map(x=>+x.dataset.number).sort((a,b)=>a-b)') == [8,9,10,11,12,13]
    page.get_by_label('演出の速さ').select_option('normal')
    freeze(page)
    before = ring(board)
    opening.locator('.result-branch[data-number="8"]').click()
    expect(board).to_have_class(re.compile('sowing'))
    advance(page, 0)
    advance(page, 230)
    assert ring(board) != before
    shot(page, tag + '_results_opening_sowing')
    opening.get_by_role('button', name='演出を飛ばす', exact=True).click()
    expect(opening.locator('.result-path')).to_contain_text('1 → 8')
    board = opening.locator('.board')
    board_numbers(board, 0)
    shot(page, tag + '_results_opening_final')
    assert pending(page) == 0
    thaw(page)
    page.close()
    print('PASS', tag, 'research-results opening path uses first 1 and second 8 with animated sowing')


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    harness = AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            browser = launch(pw)
            for tag, width, height, mobile in [('pc',1366,657,False),('phone',390,844,True)]:
                match_views(harness,browser,width,height,tag,mobile)
                lesson_views(harness,browser,width,height,tag,mobile)
                research_views(harness,browser,width,height,tag,mobile)
                result_views(harness,browser,width,height,tag,mobile)
            browser.close()
        print('R12 BROWSER PASS: physical numbering, prose labels, goals, rule destinations, research paths')
    finally:
        harness.close()


if __name__ == '__main__':
    run()
