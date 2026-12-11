"""R16 controls, AI guide, reachable random starts and readable endgame chart.

Native navigation by default. --bridge uses the existing local HTTP bridge.
The seeded random walk is replayed independently by the Python model.
"""
import json
import sys
from pathlib import Path
from adult_test_wait import wait_predicate

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go, entry_geometry, primary_controls
from test_adult_visual_browser import launch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r16'
BRIDGE = '--bridge' in sys.argv
sys.path.insert(0, str(ROOT / 'tools'))
from model import INITIAL, sow, terminal
from webdata import Reader

DATA = json.loads((ROOT / 'site/content/research.json').read_text(encoding='utf-8'))
LABELS = ['対局', 'ルール確認', '勝ち筋練習', '最善手クイズ', '自由研究', '研究結果']
LEVELS = ['入門：ランダム','初級：連続手優先','中級：4手先を読む','上級：最大8手先を読む','達人：最善手＋ミス誘導']
REMOVED = ['下段の穴を選んで対局。先に自陣を空にした人が勝ち。', '先に自分の6つの穴を空にすれば勝ち。',
           '先手で勝ち筋を維持する練習です。勝敗表を参照できない場合は「未確認」と表示します。',
           '穴を選び、終局まで試せます。', '手番側は下段（1〜6番）、相手は上段（8〜13番）。',
           '勝敗表に基づく結論と、盤面で確かめる攻略法。']


def shot(page, name, target=None):
    if target is not None:
        target.evaluate('e=>e.scrollIntoView({block:"start"})')
    page.screenshot(path=str(OUT / (name + '.png')), animations='disabled')


def ring(page, selector='.board'):
    return page.locator(selector + ' [data-slot]').evaluate_all(
        'xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')


def check_match(page, tag):
    expect(page.get_by_label('対局相手').locator('option')).to_have_text(LEVELS)
    expect(page.get_by_role('button', name='新規対局開始', exact=True)).to_be_enabled()
    expect(page.get_by_role('button', name='途中盤面から開始', exact=True)).to_be_enabled()
    entry_geometry(page, 'play')
    if tag in ('pc','phone'):
        shot(page,tag+'_match')
    # Guide is the actual published wording, not a separate mock.
    guide=page.locator('.match-explanation');guide.locator('summary').click()
    expect(guide.locator('li')).to_have_count(5)
    for i, fragment in enumerate(('同じ確率','連続手を優先','4手先','最大8手先','相手の負け手の割合')):
        expect(guide.locator('li').nth(i)).to_contain_text(fragment)
    expect(guide).to_contain_text('中級の読みで代行')
    expect(guide).to_contain_text('盤面の一様抽出ではありません')
    if tag in ('pc','phone'):
        shot(page,tag+'_levels',guide)
    guide.locator('summary').click()
    # Generate the exact witness using the same seed as the button, then replay it
    # independently. Two consecutive clicks deliberately use the same seed.
    previous=None
    for i in range(2):
        result=page.evaluate('''async ({bridge,previous})=>{
            const app=bridge?{adultRandomStart,ADULT_RANDOM_MIN}:await import('./app.mjs');
            const max=bridge?FALLBACK_MAX:(await import('./config.mjs')).FALLBACK_MAX;
            const rng=()=>{let seed=12345;return ()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32)};
            const expected=app.adultRandomStart({previous,rng:rng()});
            window.__r16Random=Math.random;Math.random=rng();return {...expected,max,min:app.ADULT_RANDOM_MIN};
        }''', {'bridge':BRIDGE,'previous':previous})
        page.get_by_role('button',name='途中盤面から開始',exact=True).click()
        page.evaluate('Math.random=window.__r16Random;delete window.__r16Random')
        expected=list(INITIAL)
        for h in result['path']:
            assert terminal(expected) is None
            expected=list(sow(expected,h)[0])
        assert expected==result['board'] and terminal(expected) is None
        assert result['min']<=sum(expected)<=result['max'] and expected!=previous
        assert ring(page)==expected[:6]+[0]+expected[6:]+[0]
        expect(page.locator('.history')).to_have_text('まだ手を選んでいません。')
        expect(page.locator('.match-meta')).to_contain_text(f'盤上 {sum(expected)}石')
        # Record format is unchanged and starts at the selected board, not at the random walk's history.
        with page.expect_download() as download:
            page.get_by_role('button',name='棋譜を書き出す',exact=True).click()
        record=json.loads(Path(download.value.path()).read_text(encoding='utf-8'))
        assert record['start']==expected and record['moves']==[] and record['initialTurn']==0 and record['human']==0
        if i==0 and tag in ('pc','phone'):
            page.evaluate('scrollTo(0,0)');shot(page,tag+'_random_match')
        previous=expected
    page.get_by_role('button',name='ヒントを表示').click()
    acts=Reader(ROOT/'site/data').actions(previous)
    expect(page.locator('.actions .tag')).to_have_text(['勝ち' if a['value']==1 else '負け' for a in acts])
    # Starting a full game still applies the next settings, and can be played immediately.
    page.get_by_role('button',name='新規対局開始',exact=True).click()
    assert ring(page)==[4]*6+[0]+[4]*6+[0]
    expect(page.locator('.board .pit:enabled')).to_have_count(6)
    print('PASS',tag,'two different legal starts, witness replay, record, local hints, fresh game and opponent guide',flush=True)


def check_results(page,tag):
    opening=page.locator('#result-opening');expect(opening).to_be_visible()
    view=opening.locator('.result-opening-view')
    branch=lambda h:opening.locator(f'.result-branch[data-hole="{h-1}"]')
    expect(view).to_have_attribute('data-depth','0')
    branch(3).click();expect(view).to_have_attribute('data-depth','1')
    assert opening.locator('.result-branch:enabled').evaluate_all('xs=>xs.map(x=>+x.dataset.number)')==[5,6]
    assert opening.locator('.board .pit:enabled').evaluate_all('xs=>xs.map(x=>+x.dataset.number)')==[5,6]
    assert opening.locator('.result-branch.is-loss:enabled').count()==0
    if tag in ('pc','phone'):
        shot(page,tag+'_opening_wins',opening.locator('.result-board-stage'))
        shot(page,tag+'_opening_choices',opening.locator('.result-branch-grid'))
    # Both winning routes, including the one absent from the old strategy example,
    # keep the strategy scope and can continue through every opponent reply.
    for h in (5,6):
        branch(h).click();expect(view).to_have_attribute('data-depth','2')
        expect(opening.get_by_label('探索範囲')).to_have_value('strategy')
        p=list(INITIAL);turn=0;goals=[0,0]
        for n in [3,h]:
            p,same,_,g=sow(p,n-1);p=list(p);goals[turn]+=g[0];goals[1-turn]+=g[1];turn=turn if same else 1-turn
        assert ring(page,'#result-opening .board')==p[:6]+[goals[turn]]+p[6:]+[goals[1-turn]]
        assert turn==1 and opening.locator('.result-branch:enabled').count()==sum(v>0 for v in p[:6])
        branch(1).click();expect(view).to_have_attribute('data-depth','3')
        path=f'3{h}1';wins=[int(n) for n in DATA['tree'][path][2]]
        assert opening.locator('.result-branch:enabled').evaluate_all('xs=>xs.map(x=>+x.dataset.hole+1)')==wins
        expect(opening.get_by_label('探索範囲')).to_have_value('strategy')
        opening.get_by_role('button',name='1手戻る',exact=True).click();opening.get_by_role('button',name='1手戻る',exact=True).click()
        expect(view).to_have_attribute('data-depth','1')
    opening.get_by_label('探索範囲').select_option('all');opening.get_by_role('button',name='範囲を切り替える').click()
    assert opening.locator('.result-branch:enabled').count()==opening.locator('.result-branch').count()
    end=page.locator('#result-endgame');chart=end.locator('.endgame-chart');expect(chart).to_be_visible()
    rows=[r for r in DATA['endgame'] if r[1]]
    expect(chart.locator('.endgame-chart-row')).to_have_count(len(rows))
    for r in rows:
        row=chart.locator(f'[data-stones="{r[0]}"]')
        expect(row.locator('.endgame-row-title')).to_contain_text(f'全 {r[1]:,}局面')
        assert row.locator('.endgame-value').evaluate_all('xs=>xs.map(x=>+x.dataset.count)')==r[4:7]
        for i,k in enumerate((4,5,6)):
            v=row.locator('.endgame-value').nth(i)
            expect(v.locator('strong')).to_have_text(f'{r[k]/r[1]*100:.1f}%')
            expect(v.locator('small')).to_have_text(f'{r[k]:,}局面')
            assert abs(float(row.locator('.endgame-bar span').nth(i).evaluate('e=>parseFloat(e.style.width)'))-100*r[k]/r[1])<0.001
        assert wait_predicate(lambda: row.evaluate('e=>e.scrollWidth<=e.clientWidth+1'))
    page.wait_for_function('document.documentElement.scrollWidth<=innerWidth')
    if tag in ('pc','phone'):
        shot(page,tag+'_endgame_chart',chart)
        shot(page,tag+'_endgame_last',chart.locator('.endgame-chart-row').last)
    expect(end.locator('.endgame-detail')).not_to_have_attribute('open','')
    end.locator('.endgame-detail > summary').click();expect(end.locator('.result-endgame-table')).to_be_visible()
    expect(end.locator('.result-endgame-table tbody tr')).to_have_count(len(rows))
    assert end.locator('.result-endgame-table').evaluate('t=>t.parentElement.scrollHeight<=t.parentElement.clientHeight+1')
    pop=page.locator('#result-population');expect(pop).to_contain_text('その局面で次に石を配る側');expect(pop).to_contain_text('先手とは限りません')
    expect(pop.locator('.result-lead')).to_contain_text('130,544,865,161')
    expect(pop.locator('.result-lead')).to_contain_text('63.98%')
    if tag in ('pc','phone'):
        shot(page,tag+'_turn_side',pop)
    print('PASS',tag,'both winning branches, opponent replies, all-mode, endgame graph counts/rates/widths, turn-side explanation',flush=True)


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    h=AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            browser=launch(pw);print('Browser',browser.version,'bridge' if BRIDGE else 'direct',flush=True)
            for tag,w,height in [('pc',1366,657),('phone',390,844),('phone360',360,780),('landscape',844,390)]:
                page=browser.new_page(viewport={'width':w,'height':height},is_mobile=w<900,has_touch=w<900,device_scale_factor=1,reduced_motion='reduce',accept_downloads=True)
                h.boot(page,'play');expect(page.locator('nav button')).to_have_text(LABELS)
                if tag in ('pc','phone'):check_match(page,tag)
                # Explicit start on a phone intentionally scrolls to the board.
                page.evaluate('scrollTo(0,0)')
                for tab,label in zip(('play','learn','practice','puzzles','research','results'),LABELS):
                    go(page,tab);expect(page.locator('h1')).to_have_text(label)
                    expect(page.locator('.view-heading .intro,.match-heading .intro')).to_have_count(0)
                    text=page.locator('#page').inner_text();assert not any(t in text for t in REMOVED)
                    if tab!='results':entry_geometry(page,tab);primary_controls(page,tab)
                if tag in ('pc','phone'):check_results(page,tag)
                page.close();print('PASS',tag,'all tab names, no title descriptions, initial geometry',flush=True)
            h.assert_local();browser.close()
    finally:
        h.close()


if __name__=='__main__':
    run()
