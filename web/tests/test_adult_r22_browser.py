"""R22: five sections, navigation, section boundaries and retained data.
Native navigation by default, --chrome/--bridge as in R10.
"""
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness
from test_adult_visual_browser import launch
from adult_r21_support import HEADINGS, IDS, check_removed_section
from test_adult_r19_browser import check_scope, check_rates, TOTAL, ROWS
from test_adult_r20_browser import geometry

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r22'


def capture(page, tag, label, locator, block='start'):
    locator.evaluate('(e,block)=>e.scrollIntoView({block,behavior:"instant"})', block)
    page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    page.screenshot(path=str(OUT / f'{tag}_{label}.png'), animations='disabled')


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    harness = AdultHarness(bridge='--bridge' in sys.argv)
    try:
        with sync_playwright() as pw:
            browser = launch(pw)
            print('Browser', browser.version, 'bridge' if harness.bridge else 'direct', flush=True)
            for tag, w, h in [('pc',1366,657),('pixel',412,839),('se',320,568)]:
                p = browser.new_page(viewport={'width':w,'height':h}, is_mobile=w<900,
                                     has_touch=w<900,device_scale_factor=1,reduced_motion='reduce')
                harness.boot(p, 'play')
                # R20 board-size regression: still compares the two surviving boards to play.
                geometry(p,tag,capture=False)
                check_removed_section(p)
                index=p.locator('.result-index')
                if tag!='se':capture(p,tag,'index',index)
                for i, section_id in enumerate(IDS):
                    index.get_by_role('button',name=HEADINGS[i],exact=True).click()
                    target=p.locator('#'+section_id)
                    expect(target).to_be_visible()
                    p.wait_for_function('id=>{const r=document.getElementById(id).getBoundingClientRect();return r.top<innerHeight && r.bottom>0}',arg=section_id)
                section=p.locator('#result-heuristics');check_scope(section);check_rates(section,TOTAL)
                button=section.get_by_role('button',name='全層を表示',exact=True)
                expect(p.get_by_role('button',name='全層を表示',exact=True)).to_have_count(1)
                expect(button).to_have_class('result-all-layers')
                expect(button).to_have_css('font-size','14px')
                p.wait_for_function('''()=>{const b=document.querySelector('#result-heuristics .result-all-layers');if(!b)return false;const r=b.getBoundingClientRect();return r.width>44&&r.height>=44&&b.scrollWidth<=b.clientWidth+1}''')
                field=section.get_by_label('盤上の石数');field.fill('8');field.press('Tab');check_rates(section,ROWS[8]);button.click();check_rates(section,TOTAL)
                expect(section.locator('.result-rate-row[data-rule="finish_safe_extra_own"]')).to_contain_text('69.20%')
                expect(p.locator('#result-mistakes .board .pit')).to_have_count(12)
                expect(p.locator('#result-verification .result-seat-table tbody tr')).to_have_count(2)
                p.wait_for_function('document.documentElement.scrollWidth<=innerWidth+1')
                # Show both boundaries (3 -> new 4 -> new 5), rather than just headings in isolation.
                if tag!='se':
                    capture(p,tag,'3_to_4',p.locator('#result-mistakes > h2'),'center')
                    capture(p,tag,'4',p.locator('#result-mistakes'))
                    capture(p,tag,'4_to_5',p.locator('#result-verification > h2'),'center')
                    capture(p,tag,'5',p.locator('#result-verification'))
                print('PASS',tag,'five sections / index / navigation / unchanged rates / board geometry',flush=True)
                p.close()
            browser.close()
        harness.assert_local()
        print('R22 BROWSER PASS',flush=True)
    finally:
        harness.close()

if __name__=='__main__':
    run()
