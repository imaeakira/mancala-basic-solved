"""R10 tree continuation: native navigation by default, optional --bridge.

The request gate is installed only by this test and released explicitly. It
checks loading and stale responses without depending on wall-clock timing.
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go
from test_adult_visual_browser import launch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from model import sow, terminal

OUT = ROOT / 'evidence/adult_r10'
BRIDGE = '--bridge' in sys.argv


def ring(board):
    return board.locator('[data-slot]').evaluate_all(
        'xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)'
    )


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    harness = AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            browser = launch(pw)
            page = browser.new_page(viewport={'width': 1366, 'height': 657},
                                    reduced_motion='reduce')
            harness.boot(page, 'results')
            opening = page.locator('#result-opening')
            view = opening.locator('.result-opening-view')
            expect(view).to_have_attribute('data-depth', '0')
            page.evaluate('''async bridge=>{
                const T=bridge?Table:(await import('./data.mjs')).Table;
                const native=T.prototype.actions;
                window.__treeGates=[];window.__treeFinished=0;window.__treeHold=true;
                T.prototype.actions=function(board){
                    if(!window.__treeHold)return native.call(this,board);
                    return new Promise(resolve=>window.__treeGates.push(async()=>{
                        const result=await native.call(this,board);
                        resolve(result);window.__treeFinished++;
                    }));
                };
                window.__treeRestore=()=>{T.prototype.actions=native};
            }''', BRIDGE)
            for depth, hole in enumerate([3, 6, 1, 5, 1], 1):
                opening.locator(f'.result-branch[data-hole="{hole-1}"]').click()
                expect(view).to_have_attribute('data-depth', str(depth))
                expect(view).to_have_attribute('data-source', 'prepared')
                expect(view).to_have_attribute('aria-busy', 'false')
            assert page.evaluate('window.__treeGates.length') == 0
            branch = opening.locator('.result-branch:enabled').first
            assert opening.locator('.result-branch:enabled').count() > 0
            chosen = int(branch.get_attribute('data-hole'))
            before = ring(opening.locator('.board'))
            branch.click()
            expect(view).to_have_attribute('data-depth', '6')
            expect(view).to_have_attribute('aria-busy', 'true')
            expect(opening.locator('.status')).to_contain_text('勝敗表を確認中')
            assert page.evaluate('window.__treeGates.length') == 1
            assert opening.locator('.board .pit:enabled').count() == 0
            opening.get_by_role('button', name='1手戻る', exact=True).click()
            expect(view).to_have_attribute('data-depth', '5')
            assert ring(opening.locator('.board')) == before
            page.evaluate('window.__treeHold=false;window.__treeGates.shift()()')
            page.wait_for_function('window.__treeFinished===1')
            expect(view).to_have_attribute('data-depth', '5')
            assert ring(opening.locator('.board')) == before
            print('PASS prepared 5 plies, sixth-ply loading, back during request ignores late response', flush=True)

            opening.locator(f'.result-branch[data-hole="{chosen}"]').click()
            expect(view).to_have_attribute('data-depth', '6')
            expect(view).to_have_attribute('aria-busy', 'false')
            expect(opening.locator('.status')).to_contain_text('未確認')
            assert opening.locator('.result-branch:enabled').count() > 0
            expect(opening.get_by_role('button', name='表を再取得', exact=True)).to_be_enabled()
            expect(opening.locator('.status')).not_to_contain_text('先手が勝つ')
            expect(opening.locator('.status')).not_to_contain_text('後手が勝つ')
            opening.get_by_role('button', name='手番側で続きを体験', exact=True).click()
            expect(page.locator('.puzzle-evaluation')).to_contain_text('未確認')
            expect(page.get_by_role('button', name='最後まで自動で進める', exact=True)).to_be_disabled()
            page.get_by_role('button', name='答えを見る', exact=True).click()
            tags = page.locator('.puzzle-hints .actions .tag').all_text_contents()
            assert tags and all(x == '未確認' for x in tags), tags
            page.get_by_role('button', name='研究結果へ戻る', exact=True).click()
            expect(view).to_have_attribute('data-depth', '6')
            page.evaluate('window.__treeRestore()')
            print('PASS unavailable values remain unknown through the puzzle handoff', flush=True)

            opening.get_by_label('探索範囲').select_option('all')
            opening.get_by_role('button', name='範囲を切り替える', exact=True).click()
            opening.get_by_role('button', name='初期盤面', exact=True).click()
            current, turn, goals, depth = [4]*12, 0, [0, 0], 0
            while terminal(current) is None:
                expect(view).to_have_attribute('aria-busy', 'false')
                expect(view).to_have_attribute('data-depth', str(depth))
                assert ring(opening.locator('.board')) == current[:6] + [goals[turn]] + current[6:] + [goals[1-turn]]
                branch = opening.locator('.result-branch:enabled').first
                hole = int(branch.get_attribute('data-hole'))
                branch.click()
                child, same, _, added = sow(current, hole)
                goals[turn] += added[0]
                goals[1-turn] += added[1]
                current, turn = list(child), turn if same else 1-turn
                depth += 1
                assert depth < 100
            expect(view).to_have_attribute('data-depth', str(depth))
            expect(opening.locator('.status')).to_contain_text('終局')
            assert depth > 5
            assert ring(opening.locator('.board')) == current[:6] + [goals[turn]] + current[6:] + [goals[1-turn]]
            print(f'PASS 48-stone initial board can be manually explored through {depth} plies to terminal without a tree-depth cap', flush=True)

            go(page, 'research')
            expect(page.locator('.research-modes,.tree-view')).to_have_count(0)
            current = [0, 0, 1, 0, 1, 2, 0, 0, 0, 2, 0, 2]
            for i,v in enumerate(current):
                page.locator(f'.board-editor [data-board-index="{i}"]').fill(str(v))
            page.get_by_role('button', name='この盤面を調べる', exact=True).click()
            board = page.locator('.research-free-board .board')
            turn, goals, depth = 0, [0, 0], 0
            while terminal(current) is None:
                expected=current[:6]+[goals[turn]]+current[6:]+[goals[1-turn]]
                # Physical layout is fixed; data-slot is mover-relative.
                page.wait_for_function('''xs=>{const b=document.querySelector('.research-free-board .board');return b&&JSON.stringify([...b.querySelectorAll('[data-slot]')].sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count))===JSON.stringify(xs)}''',arg=expected)
                expect(page.locator('.research-position-value')).not_to_contain_text('確認中')
                choices = page.locator('.research-free-actions .actions button')
                tags = choices.locator('.tag').all_text_contents()
                assert tags and all(x in ('勝ち','負け') for x in tags),tags
                chosen_index=tags.index('勝ち') if '勝ち' in tags else 0
                hole=int(choices.nth(chosen_index).get_attribute('data-hole'))
                choices.nth(chosen_index).click()
                child,same,_,added=sow(current,hole);goals[turn]+=added[0];goals[1-turn]+=added[1]
                current,turn=list(child),turn if same else 1-turn;depth+=1
                assert depth<100
            expect(page.locator('.research-position-value')).to_contain_text('終局')
            assert ring(board)==current[:6]+[goals[turn]]+current[6:]+[goals[1-turn]]
            assert depth>4 and (turn if terminal(current)==1 else 1-turn)==0
            page.get_by_role('button',name='1手戻す',exact=True).click()
            expect(page.locator('.research-free-actions .actions button').first).to_be_enabled()
            print(f'PASS sample explored on free board to terminal in {depth} plies, exact local values and undo',flush=True)
            harness.assert_local()
            browser.close()
            print('OPENING R10 BROWSER PASS: 4 groups; no page errors or external/child requests')
    finally:
        harness.close()


if __name__ == '__main__':
    run()
