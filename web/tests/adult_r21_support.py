"""Exact UI expectations for the R3 rules census; shared with older regressions."""
from playwright.sync_api import expect
from adult_test_wait import wait_predicate

FIELDS=('finish_any_n','no_finish_unsafe_any_n','neither_n')

def unpack(data):
    d=data['reach_rules']
    return [dict(zip(d['columns'],r)) for r in d['rows']],dict(zip(d['columns'],d['total']))

def rate(h,n):
    return f'{100*h/n:.2f}%' if n else '該当なし'

def pair(h,n):
    return f'{h:,} / {n:,}（{rate(h,n)}）'

def check_rules_table(end,data):
    rows,_=unpack(data)
    details=end.locator('.endgame-detail')
    if details.get_attribute('open') is None: details.locator('summary').click()
    expect(details).to_have_attribute('open','')
    table=details.locator('.result-endgame-table');expect(table).to_be_visible()
    expected=[[f"{r['n']}石",f"{r['choice_positions']:,}",*[pair(r['choice_'+k],r['choice_positions']) for k in FIELDS],pair(r['choice_rule2_resolves_n'],r['choice_no_finish_unsafe_any_n'])] for r in rows]
    expect(table.locator('tbody tr')).to_have_count(49)
    for i,col in enumerate(zip(*expected),1):expect(table.locator(f'tbody tr > :nth-child({i})')).to_have_text(list(col))
    assert wait_predicate(lambda:table.evaluate('e=>e.parentElement.scrollWidth<=e.parentElement.clientWidth+1&&document.documentElement.scrollWidth<=innerWidth+1'))

def check_rule_chart(end,data,all_layers=False):
    rows,total=unpack(data);chart=end.locator('.endgame-chart');expect(chart).to_be_visible()
    for r in [total]+(rows if all_layers else [rows[0],rows[8],rows[20],rows[48]]):
        n=r['n'];den=r['choice_positions']
        if n==-1:end.get_by_role('button',name='全層を表示',exact=True).click()
        else:
            field=end.get_by_label('規則を比較する盤上の石数');field.fill(str(n));field.press('Tab')
        expect(chart).to_have_attribute('data-layer',str(n));row=chart.locator('.endgame-chart-row');expect(row).to_have_attribute('data-stones',str(n))
        expect(row.locator('.endgame-row-title')).to_contain_text(f'全 {den:,}局面')
        expect(row.locator('.endgame-value strong')).to_have_text([rate(r['choice_'+k],den) for k in FIELDS])
        expect(row.locator('.endgame-value small')).to_have_text([f"{r['choice_'+k]:,}局面" for k in FIELDS])
        assert wait_predicate(lambda:row.evaluate('e=>e.scrollWidth<=e.clientWidth+1'))
        for i,k in enumerate(FIELDS):
            expect(row.locator('.endgame-value').nth(i)).to_have_attribute('data-count',str(r['choice_'+k]))
            expected=100*r['choice_'+k]/den if den else 0
            assert wait_predicate(lambda:abs(float(row.locator('.endgame-bar span').nth(i).evaluate('e=>parseFloat(e.style.width)'))-expected)<.001)
    end.get_by_role('button',name='全層を表示',exact=True).click();expect(chart).to_have_attribute('data-layer','-1')
