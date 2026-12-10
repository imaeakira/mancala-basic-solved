"""Measure only the synchronous AI search (not the presentation/180ms think delay).
Same fixed starts at native and 6x CPU throttle. Normal navigation by default.
"""
import json
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from test_adult_r10_browser import AdultHarness
from test_adult_visual_browser import launch

ROOT=Path(__file__).resolve().parents[1]
BRIDGE='--bridge' in sys.argv

def run():
    h=AdultHarness()
    try:
        with sync_playwright() as pw:
            browser=launch(pw)
            p=browser.new_page(viewport={'width':412,'height':839},is_mobile=True,has_touch=True,reduced_motion='reduce')
            h.boot(p);expect(p.locator('#coverage')).to_be_hidden()
            cdp=p.context.new_cdp_session(p)
            for rate in (1,6):
                cdp.send('Emulation.setCPUThrottlingRate',{'rate':rate})
                result=p.evaluate('''async bridge=>{
                    const app=bridge?{adultAdvancedSearch,adultRandomStart}:await import('./app.mjs');
                    const initial=bridge?INITIAL:(await import('./model.mjs')).INITIAL;
                    const starts=[initial,...Array.from({length:12},(_,i)=>{
                        let s=i+100;return app.adultRandomStart({min:12,max:20,rng:()=>((s=(Math.imul(s,1664525)+1013904223)>>>0)/2**32)}).board;
                    })];
                    const results=[];for(const board of starts){const start=performance.now(),r=app.adultAdvancedSearch(board);results.push({ms:performance.now()-start,depth:r.depth,nodes:r.nodes,board})}return results;
                }''',BRIDGE)
                print(json.dumps({'rate':rate,'results':result}),flush=True)
            h.assert_local();browser.close()
    finally:h.close()
if __name__=='__main__':run()
