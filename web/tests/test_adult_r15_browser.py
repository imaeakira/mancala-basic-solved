"""R15: conditional census values, explanation and responsive table.
Normal navigation is the default; --chrome or --bridge as in R10.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness, go, entry_geometry
from test_adult_visual_browser import launch
from test_adult_r19_browser import check_scope,check_rates,check_trend,check_secondary,geometry,TOTAL

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/adult_r15'
BRIDGE = '--bridge' in sys.argv
DATA = json.loads((ROOT / 'site/content/research.json').read_text(encoding='utf-8'))


def check_table(page, tag):
    section=page.locator('#result-heuristics')
    check_scope(section);check_rates(section,TOTAL)
    check_trend(section,all_rules=False);check_secondary(section)
    print('PASS',tag,'reachable choice table, scope, notes and geometry',geometry(page,section),flush=True)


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
