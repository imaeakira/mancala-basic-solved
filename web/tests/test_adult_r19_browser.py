"""R19 census: exact displayed counts, layer controls and responsive geometry.

Normal navigation is the default. --bridge uses the existing restricted runner.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness
from test_adult_visual_browser import launch

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/adult_r19'
BRIDGE='--bridge' in sys.argv
DATA=json.loads((ROOT/'site/content/research.json').read_text(encoding='utf-8'))
CENSUS=DATA['reach_choice']
ROWS=[dict(zip(CENSUS['columns'],r)) for r in CENSUS['rows']]
TOTAL=dict(zip(CENSUS['columns'],CENSUS['total']))
RULES=DATA['heuristic_rules']


def rate(a,b):
    return f'{a/b*100:.2f}%' if b else '—'


def expected_rates(row):
    return [rate(row[k+'_choice_correct_n'],row['choice_n']) for k in RULES]+[rate(row['random_choice_units60'],60*row['choice_n'])]


def check_rates(section,row):
    host=section.locator('.result-accuracy-view')
    expect(host).to_have_attribute('data-layer','all' if row['n'] is None else str(row['n']))
    expect(host.locator('.result-sample')).to_contain_text(f"選び分けが要る盤 {row['choice_n']:,}件 ／ 非終局 {row['positions']:,}件（{rate(row['choice_n'],row['positions'])}）")
    expect(host.locator('.result-rate-label strong:last-child')).to_have_text(expected_rates(row))
    for rule in RULES:
        expect(host.locator(f'[data-rule="{rule}"] .small')).to_have_text(f"{row[rule+'_choice_correct_n']:,} / {row['choice_n']:,} 件で最善手")
    if not row['choice_n']:
        expect(host.locator('.result-sample')).to_contain_text('対象なし')


def check_trend(section,all_rules=True):
    trend=section.locator('.reach-choice-layers')
    if trend.get_attribute('open') is None: trend.locator('summary').click()
    expect(trend).to_have_attribute('open','')
    for k in RULES if all_rules else [RULES[-1]]:
        trend.get_by_label('比較する目安').select_option(k)
        expect(trend.locator('.reach-choice-trend')).to_have_attribute('data-rule',k)
        expect(trend.locator('tbody tr')).to_have_count(49)
        for col,values in enumerate(zip(*[[f"{r['n']}石",f"{r['choice_n']:,}",rate(r['choice_n'],r['positions']),rate(r[k+'_choice_correct_n'],r['choice_n']),rate(r['random_choice_units60'],60*r['choice_n'])] for r in ROWS]),1):
            expect(trend.locator(f'tbody tr > :nth-child({col})')).to_have_text(list(values))
    return trend


def check_scope(section):
    expect(section).to_contain_text('初期盤面から到達可能')
    expect(section).to_contain_text('選び分けが要る盤')
    expect(section.locator('.reach-choice-summary')).to_contain_text('63,614,428,964 局面（48.73%）')
    expect(section.get_by_label('比べる盤の集め方')).to_have_count(0)
    expect(section.locator('#result-endgame-choice')).to_have_count(0)
    for old in ('95%区間','8石以下の全配置','模擬対局','到達可能な序盤局面を均等に抽出'):
        expect(section).not_to_contain_text(old)
    expect(section.locator('.result-glossary-items li')).to_have_count(8)
    expect(section.locator('.result-glossary')).to_have_attribute('open','')


def check_secondary(section):
    chart=section.locator('.reach-choice-holes')
    expect(chart.locator('.result-rate-label strong:last-child')).to_have_text([rate(TOTAL[f'hole{i}_win_n'],TOTAL[f'hole{i}_legal_n']) for i in range(1,7)])
    expect(chart.locator('.small')).to_have_text([f"{TOTAL[f'hole{i}_win_n']:,} / {TOTAL[f'hole{i}_legal_n']:,} 件" for i in range(1,7)])
    facts=[('extra_any_n','choice_n'),('extra_all_lose_n','extra_any_n'),('no_rule_correct_n','choice_n'),('all_rules_correct_n','choice_n')]
    expect(section.locator('.reach-choice-fact .result-rate-label strong:last-child')).to_have_text([rate(TOTAL[a],TOTAL[b]) for a,b in facts])
    expect(section.locator('.reach-choice-fact .small')).to_have_text([f'{TOTAL[a]:,} / {TOTAL[b]:,} 件' for a,b in facts])
    details=section.locator('.reach-choice-distribution')
    if details.get_attribute('open') is None: details.locator('summary').click()
    expect(details).to_have_attribute('open','')
    expected=[[str(l),str(w),f"{TOTAL[f'l{l}_w{w}']:,}",rate(TOTAL[f'l{l}_w{w}'],TOTAL['choice_n'])] for l in range(2,7) for w in range(1,l)]
    for i,values in enumerate(zip(*expected),1):
        expect(details.locator(f'tbody tr > :nth-child({i})')).to_have_text(list(values))
    supplemental=section.locator('details:has(> summary:text-is("割合と集計方法の補足"))')
    if supplemental.get_attribute('open') is None: supplemental.locator('summary').click()
    expect(supplemental).to_have_attribute('open','')
    expect(supplemental).to_contain_text('対局での出やすさや人間の勝率ではありません')
    expect(supplemental).to_contain_text('分子と分母をそれぞれ合計してから割ります')
    expect(supplemental).to_contain_text('分母が0の時は対象なし（—）')
    return details,supplemental


def geometry(page,section):
    # Wait on actual geometry, rather than a single read after resize/selection.
    js='''e=>{const rect=x=>x.getBoundingClientRect(),visible=x=>x.getClientRects().length>0;
      const nodes=[...e.querySelectorAll('h2,h3,p,li,button,input,select,.result-rate-row,th,td,.result-table-scroll')].filter(visible);
      const outside=nodes.filter(x=>rect(x).left<-.5||rect(x).right>innerWidth+.5||x.scrollWidth>x.clientWidth+1&&x.clientWidth>0).map(x=>x.textContent.slice(0,80));
      const controls=[...e.querySelectorAll('.result-number-picker button,.result-number-picker input')];
      const overlap=controls.some((x,i)=>controls.slice(i+1).some(y=>{let a=rect(x),b=rect(y);return Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1}));
      return {outside,overlap,width:innerWidth,scroll:document.documentElement.scrollWidth,ok:!outside.length&&!overlap&&document.documentElement.scrollWidth<=innerWidth+1}}'''
    page.wait_for_function('''()=>{const e=document.querySelector('#result-heuristics');if(!e)return false;return ('''+js+''')(e).ok}''',timeout=10000)
    report=section.evaluate(js)
    assert report['ok'],report
    return report


def capture(page,section,tag):
    # Capture the whole main section in successive viewport-sized PNGs.
    trend=section.locator('.reach-choice-layers')
    trend.locator('summary').click();expect(trend).not_to_have_attribute('open','')
    section.locator('.result-accuracy-view').get_by_role('button',name='全層を表示').click()
    check_rates(section,TOTAL)
    section.evaluate('e=>e.scrollIntoView({block:"start"})')
    box=section.bounding_box();height=page.viewport_size['height']
    top=page.evaluate('scrollY')+box['y']; bottom=top+box['height']; step=height-60
    for i,y in enumerate(range(int(top),int(bottom),step),1):
        page.evaluate('(y)=>scrollTo(0,y)',y)
        page.wait_for_function('y=>Math.abs(scrollY-y)<=2',arg=y)
        page.screenshot(path=str(OUT/f'{tag}_section_{i:02d}.png'),animations='disabled')
    trend.locator('summary').click();expect(trend).to_have_attribute('open','')
    for label,target in [('layers_start',trend.locator('thead')),('layers_end',trend.locator('tbody tr').last)]:
        target.evaluate('e=>e.scrollIntoView({block:"center"})')
        page.screenshot(path=str(OUT/f'{tag}_{label}.png'),animations='disabled')


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    h=AdultHarness(bridge=BRIDGE)
    try:
        with sync_playwright() as pw:
            b=launch(pw);print('Browser',b.version,'bridge' if BRIDGE else 'direct',flush=True)
            for tag,w,ht in [('se',320,568),('pixel',412,839),('pc',1366,657)]:
                p=b.new_page(viewport={'width':w,'height':ht},is_mobile=w<900,has_touch=w<900,device_scale_factor=1,reduced_motion='reduce')
                h.boot(p,'results');section=p.locator('#result-heuristics');expect(section).to_be_visible()
                check_scope(section);check_rates(section,TOTAL)
                input_=section.get_by_label('盤上の石数')
                for n in (range(49) if tag=='pc' else [0,2,3,8,20,35,47,48]):
                    input_.fill(str(n));input_.press('Tab');check_rates(section,ROWS[n])
                section.get_by_role('button',name='石数を1つ減らす').click();expect(input_).to_have_value('47');check_rates(section,ROWS[47])
                input_.focus();input_.press('ArrowRight');expect(input_).to_have_value('48');check_rates(section,ROWS[48]);expect(input_).to_be_focused()
                section.get_by_role('button',name='全層を表示').click();check_rates(section,TOTAL)
                check_trend(section,all_rules=tag=='pc');check_secondary(section);print('PASS',tag,geometry(p,section),flush=True)
                capture(p,section,tag);p.close()
            b.close()
        h.assert_local();print('R19 BROWSER PASS',flush=True)
    finally: h.close()

if __name__=='__main__': run()
