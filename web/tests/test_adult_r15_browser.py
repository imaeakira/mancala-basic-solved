"""R15: conditional census values, explanation and responsive table.
Normal navigation is the default; --chrome or --bridge as in R10.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go, entry_geometry
from test_adult_visual_browser import launch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r15'
BRIDGE = '--bridge' in sys.argv
DATA = json.loads((ROOT / 'site/content/research.json').read_text(encoding='utf-8'))


def percent(actual, expected):
    if expected is None:
        assert actual == '—', actual
    else:
        assert actual.endswith('%') and abs(float(actual[:-1]) - expected*100) <= 0.05000001, (actual, expected)


def shot(page, target, name):
    target.evaluate('e=>e.scrollIntoView({block:"start"})')
    page.screenshot(path=str(OUT / (name + '.png')), animations='disabled')


def check_table(page, tag):
    section = page.locator('#result-heuristics')
    view = section.locator('#result-endgame-choice')
    expect(view.locator('h3')).to_have_text('選び分けが要る盤だけの割合')
    expect(view).to_contain_text('「8石以下の全配置」のうち、勝ち手と負け手が混ざる盤だけ')
    expect(view).to_contain_text('到達可能な序盤局面や模擬対局では未集計')
    expect(view).to_contain_text('0〜2石では対象がなく、割合は —')
    table = view.locator('.result-choice-table')
    expect(table.locator('thead th')).to_have_text(['石数','選び分け／勝ち手あり','右端','連続優先','安全複合','ランダム（期待値）'])
    data = DATA['endgame_choice']['rows']
    expect(table.locator('tbody tr')).to_have_count(len(data))
    for row, r in zip(table.locator('tbody tr').all(), data):
        cells = row.locator('th,td')
        expect(cells.nth(0)).to_have_text(f'{r["n"]}石')
        expect(cells.nth(1).locator('span')).to_have_text(f'{r["choice_n"]:,}')
        expect(cells.nth(1).locator('small')).to_have_text(f'／{r["winning_n"]:,}')
        for i, hits in enumerate(r['correct_n']):
            expect(cells.nth(i+2).locator('span')).to_have_text(f'{hits:,}')
            percent(cells.nth(i+2).locator('small').inner_text(), r['rates'][i])
        percent(cells.nth(5).inner_text(), r['random_expected'])
    eligible = [r for r in data if r['choice_n']]
    assert [r['n'] for r in eligible] == list(range(3,9))
    assert all(all(v<r['random_expected'] for v in r['rates']) for r in eligible)
    expect(view.locator('.result-choice-finding')).to_have_text('3〜8石では、3つの目安はいずれもランダムに選ぶ期待値を下回っています。')
    report = table.evaluate('''t=>{const h=t.parentElement,r=t.getBoundingClientRect();return {client:h.clientWidth,scroll:h.scrollWidth,left:r.left,right:r.right,width:r.width,vw:innerWidth,cellOverflow:[...t.querySelectorAll('th,td')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent)}}''')
    assert report['scroll']<=report['client']+1 and report['left']>=0 and report['right']<=report['vw']+1 and not report['cellOverflow'], (tag,report)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), tag
    if tag in ('pc','phone'):
        shot(page,view,tag+'_choice_table')
    supplemental = section.locator('details').filter(has=page.locator('summary',has_text='割合と調べ方の補足'))
    if supplemental.get_attribute('open') is None:
        supplemental.locator('summary').click()
    expect(supplemental).to_contain_text('指せる穴が1つしかない盤')
    expect(supplemental).to_contain_text('どの穴を選んでも勝てる盤')
    expect(supplemental).to_contain_text('直前の「選び分けが要る盤だけの割合」で確認できます（8石以下の全配置のみ）')
    if tag in ('pc','phone'):
        shot(page,supplemental,tag+'_choice_supplement')
    section.get_by_label('比べる盤の集め方').select_option('walk_random')
    expect(view).to_contain_text('到達可能な序盤局面や模擬対局では未集計')
    expect(table.locator('tbody tr')).to_have_count(len(data))
    print('PASS',tag,'all counts, conditional rates, scope, finding, note and geometry',report,flush=True)


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    harness=AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            print('Browser',browser.version,'bridge' if BRIDGE else 'direct',flush=True)
            for tag,w,h in [('pc',1366,657),('phone',390,844),('phone360',360,780),('phone320',320,780),('landscape',844,390)]:
                page=browser.new_page(viewport={'width':w,'height':h},is_mobile=w<900,has_touch=w<900,device_scale_factor=1,reduced_motion='reduce')
                harness.boot(page,'play')
                expect(page.locator('.board')).to_be_visible()
                if tag=='pc':
                    assert not any(u.endswith('/research.json') for u in harness.requests), harness.requests
                for tab in ('play','learn','practice','puzzles','research'):
                    if tab!='play': go(page,tab)
                    expect(page.locator('.board')).to_be_visible()
                    entry_geometry(page,tab)
                go(page,'results')
                check_table(page,tag)
                page.close()
            browser.close()
        harness.assert_local()
        print('R15 BROWSER PASS',flush=True)
    finally:
        harness.close()


if __name__=='__main__':
    run()
