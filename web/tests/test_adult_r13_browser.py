"""R13: viewport includes actual controls and evaluations, responsive statistics.
Native navigation by default; use --bridge only in restricted environments.
"""
import json
import sys
from pathlib import Path
from adult_test_wait import retry_geometry

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go, entry_geometry, rect_in_view
from test_adult_visual_browser import launch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r13'
BRIDGE = '--bridge' in sys.argv
SIZES = [('pc',1366,657), ('phone',390,844), ('phone360',360,780), ('phone320',320,780), ('landscape',844,390)]
DATA = json.loads((ROOT / 'site/content/puzzles.json').read_text(encoding='utf-8'))['puzzles']
PUBLICATION = json.loads((ROOT / 'site/content/research-publication.json').read_text(encoding='utf-8'))


def shot(page, name, target=None):
    if target is not None:
        target.evaluate('e=>e.scrollIntoView({block:"start"})')
    page.screenshot(path=str(OUT / (name + '.png')), animations='disabled')


def check_rect(locator, label):
    assert rect_in_view(locator), (label, locator.bounding_box())
    box = locator.bounding_box()
    return round(box['y']+box['height'], 2)


def puzzle_controls(page, tag, phase):
    expect(page.locator('.puzzle-evaluation')).to_contain_text('局面' if phase=='root' else '')
    geometry = entry_geometry(page, 'puzzles') if phase == 'root' else None
    metrics = {}
    for sel in ('.puzzle-primary > .status', '.puzzle-evaluation', '.puzzle-navigation', '.puzzle-commands'):
        metrics[sel] = check_rect(page.locator(sel), (tag, phase, sel))
        if tag!='landscape':
            assert metrics[sel]<=page.viewport_size['height']-4, (tag,phase,sel,metrics[sel])
    for sel in ('.puzzle-navigation button','.puzzle-commands button'):
        for item in page.locator(sel).all():
            check_rect(item, (tag, phase, item.inner_text()))
            assert item.evaluate('''e=>{const r=e.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.closest('button')===e}'''), (tag, phase, item.inner_text())
    # Ensure the verdict, evaluation and commands don't occupy the same rectangles.
    boxes = [page.locator(s).bounding_box() for s in ('.puzzle-primary > .status','.puzzle-evaluation','.puzzle-navigation','.puzzle-commands')]
    for i,a in enumerate(boxes):
        for b in boxes[i+1:]:
            assert min(a['x']+a['width'],b['x']+b['width'])-max(a['x'],b['x']) <= 0.5 or min(a['y']+a['height'],b['y']+b['height'])-max(a['y'],b['y']) <= 0.5, (tag,phase,a,b)
    return {'viewport':page.viewport_size, 'phase':phase, 'bottoms':metrics, 'board':geometry['board'] if geometry else None}


@retry_geometry
def no_horizontal_scroll(table, page):
    report = table.evaluate('''t=>{const p=t.parentElement,r=t.getBoundingClientRect();return {scroll:p.scrollWidth,client:p.clientWidth,left:r.left,right:r.right,width:r.width,vw:innerWidth}}''')
    assert report['scroll'] <= report['client']+1 and report['left']>=0 and report['right']<=report['vw']+1,report
    return report


def research_near_board(page, tag):
    expect(page.locator('.research-free-actions .action')).to_have_count(6)
    a=page.locator('.research-free-actions .actions').bounding_box()
    b=page.locator('.research-free-board .board').bounding_box()
    editor=page.locator('.research-free-editor').bounding_box()
    assert not any(x in page.locator('#page').text_content() for x in ('手番側（a）','相手（b）','手番側(a)','相手(b)'))
    # Six evaluations before the editor on phones; the desktop retains side-by-side columns.
    if tag.startswith('phone'):
        assert a['y']+a['height'] < editor['y'], (a,b,editor)
        assert a['y']-(b['y']+b['height']) < 180, (a,b)
    if tag=='phone':
        assert a['y']+a['height']<=page.viewport_size['height']+1, (a,b)
        shot(page,'phone_research_free')
    if tag=='pc':
        assert a['x']>b['x']+b['width'], (a,b)
        assert all(x.evaluate('''e=>{const r=document.createRange();r.selectNodeContents(e);return [...r.getClientRects()].filter(v=>v.width>0).length===1}''') for x in page.locator('.research-free-actions .action strong').all())
        shot(page,'pc_research_free')
    return dict(board_bottom=b['y']+b['height'],actions_top=a['y'],actions_bottom=a['y']+a['height'])


def population(page, tag):
    section=page.locator('#result-population');expect(section).to_be_visible()
    expect(section).to_contain_text('130,544,865,161')
    expect(section).to_contain_text('9.33%')
    expect(section).to_contain_text('38.00%')
    expect(section).to_contain_text('63.98%')
    expect(section).to_contain_text('別の全規模の実装とは未照合')
    expect(section.locator('.result-reachable-table tbody tr')).to_have_count(6)
    rows=section.locator('.result-full-reach-table tbody tr')
    expect(rows).to_have_count(49)
    for row,expected in zip(rows.all(), PUBLICATION['reachable_all']['layers']):
        cells=row.locator('th,td').all_text_contents()
        assert cells[:3] == [f'{expected["stones"]}石', f'{expected["arrangements"]:,}', f'{expected["positions"]:,}'], cells
        for actual,n,d in ((cells[3],expected['positions'],expected['arrangements']), (cells[4],expected['wins'],expected['positions'])):
            if d==0: assert actual=='—',cells
            else:
                target=n/d*100
                decimals=len(actual.rstrip('%').split('.')[-1]) if '.' in actual else 0
                assert abs(float(actual.rstrip('%'))-target) <= 0.5*10**(-decimals)+1e-10, (cells,target)
    if tag in ('pc','phone'):
        shot(page,tag+'_reach_summary',section)
    section.locator('.result-all-reachable > summary').click()
    report=no_horizontal_scroll(section.locator('.result-full-reach-table'),page)
    if tag in ('pc','phone'):
        shot(page,tag+'_reach_layers',section.locator('.result-all-reachable'))
    return report


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    h=AdultHarness(bridge=BRIDGE);metrics=[]
    try:
        with sync_playwright() as pw:
            b=launch(pw)
            print('Browser',b.version,'bridge' if BRIDGE else 'direct',flush=True)
            for tag,w,ht in SIZES:
                page=b.new_page(viewport={'width':w,'height':ht},is_mobile=w<900,has_touch=w<900,device_scale_factor=1,reduced_motion='reduce')
                h.boot(page,'puzzles');expect(page.locator('.puzzle-stage')).to_be_visible()
                m={'name':tag,'root':puzzle_controls(page,tag,'root')}
                if tag in ('pc','phone'):shot(page,tag+'_puzzle_initial')
                q=next(x for x in DATA if x['id']==page.locator('.puzzle-stage').get_attribute('data-problem-id'))
                # Choose a wrong first hand; the opponent may reply before the test observes it.
                bad=next(a['hole'] for a in q['actions'] if a['value']==0)
                page.locator(f'.board [data-slot="{bad-1}"]').click()
                expect(page.locator('.puzzle-primary > .status')).to_contain_text('不正解')
                page.wait_for_function("""()=>{const stage=document.querySelector('.puzzle-stage');const text=stage?.querySelector('.event-text')?.textContent;return stage&&(stage.classList.contains('finished')||text==='あなたの手番')}""",timeout=15000)
                page.evaluate('scrollTo(0,0)')
                if tag!='landscape':
                    m['after_move']=puzzle_controls(page,tag,'after_move')
                    if tag in ('pc','phone'):shot(page,tag+'_puzzle_after_move')
                    auto=page.get_by_role('button',name='最後まで自動で進める',exact=True)
                    if auto.is_enabled():
                        auto.click()
                        expect(page.locator('.puzzle-stage.finished')).to_be_visible(timeout=20000)
                    expect(page.locator('.puzzle-stage.finished')).to_be_visible(timeout=20000)
                    page.evaluate('scrollTo(0,0)')
                    m['terminal']=puzzle_controls(page,tag,'terminal')
                    if tag in ('pc','phone'):shot(page,tag+'_puzzle_terminal')
                for tab in ('play','practice','learn','research'):
                    go(page,tab);entry_geometry(page,tab)
                    if tag!='landscape':
                        controls={'play':['新規対局開始','途中盤面から開始'],'practice':['新規対局開始','練習用の盤面'],'learn':['答えを見る','もう一度','次のルール'],'research':['初期盤面','小さい表の局面']}[tab]
                        m[tab]={title:check_rect(page.get_by_role('button',name=title,exact=True),(tag,tab,title)) for title in controls}
                        indicator={'play':'.game-event','practice':'.game-event','learn':'.lesson-panel > .status','research':'.research-position-value'}[tab]
                        m[tab]['evaluation']=check_rect(page.locator(indicator).first,(tag,tab,indicator))
                m['research_actions']=research_near_board(page,tag)
                if tag in ('pc','phone'):
                    page.get_by_role('button',name='小さい表の局面',exact=True).click()
                    expect(page.locator('.research-position-value')).to_have_text('手番側：勝ち')
                    expect(page.locator('.research-free-actions .action').first).to_be_visible()
                    page.evaluate('scrollTo(0,0)')
                    shot(page,tag+'_research_known_values')
                go(page,'results');expect(page.locator('#result-first')).to_be_visible()
                if tag!='landscape':
                    details=page.locator('#result-heuristics details').filter(has=page.locator('summary',has_text='石数ごとの一覧を見る'))
                    details.locator('summary').click()
                    trend=details.locator('.result-trend');expect(trend).to_be_visible()
                    m['trend']=no_horizontal_scroll(trend,page)
                    expect(trend.locator('thead th')).to_have_count(5)
                    if tag=='phone':shot(page,'phone_heuristics_trend',details)
                    m['population']=population(page,tag)
                metrics.append(m);page.close()
                print('PASS',tag,json.dumps(m,ensure_ascii=False),flush=True)
            b.close()
        h.assert_local()
        (OUT/'geometry.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print('R13 BROWSER PASS',flush=True)
    finally:
        h.close()


if __name__=='__main__':
    run()
