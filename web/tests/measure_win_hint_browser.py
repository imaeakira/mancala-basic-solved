"""Compare original and revised hint display in fresh 390px Chromium pages.
Usage: python tests/measure_win_hint_browser.py BASE.zip --bridge
Only the site tree of BASE.zip is extracted into a temporary directory.
"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path
from playwright.sync_api import sync_playwright
import test_adult_r10_browser as adult
import kids_r20_support as kids
from test_adult_r23_browser import boot
from test_adult_visual_browser import launch
import adult_r27_support as support
from adult_r27_support import install_fixture_route
from test_kids_r21_browser import setup, ready
from test_win_hint_r1n_browser import set_position, FIX

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = '--bridge' in sys.argv
TIMING = '''async ([name,primary,rank])=>{
 const button=[...document.querySelectorAll('button')].find(e=>e.textContent.trim()===name&&!e.disabled);
 if(!button)throw Error('hint button');
 const visible=s=>[...document.querySelectorAll(s)].some(e=>e.getClientRects().length>0);
 const start=performance.now();let first=null,second=null,obs,timer;
 return new Promise((resolve,reject)=>{
  function finish(){clearTimeout(timer);obs.disconnect();resolve({primary_ms:first,rank_ms:second})}
  function check(){if(first===null&&visible(primary))first=performance.now()-start;
   if(rank){
    const state=document.querySelector('.match-hints,.hint-note')?.dataset.hintRankState;
    if(state==='unavailable'){clearTimeout(timer);obs.disconnect();reject(Error('ranking unavailable'));return}
    if(state==='ready'&&second===null&&visible(rank))second=performance.now()-start;
   }
   if(first!==null&&(!rank||second!==null))finish();}
  obs=new MutationObserver(check);obs.observe(document.body,{subtree:true,childList:true,attributes:true});
  timer=setTimeout(()=>{obs.disconnect();reject(Error('hint did not settle'))},90000);button.click();check();
 });
}'''

def run(base):
    results=[]
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(base) as z, sync_playwright() as pw:
        path=Path(tmp)
        for member in z.namelist():
            if member.startswith('site/') and '..' not in Path(member).parts:
                z.extract(member,path)
        browser=launch(pw)
        try:
            for version,root in [('base',path),('r1n',ROOT)]:
                adult.ROOT=kids.ROOT=support.ROOT=root
                a=adult.AdultHarness(bridge=BRIDGE);k=kids.KidsBrowser(BRIDGE)
                try:
                    for trial in range(3):
                        p=browser.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');install_fixture_route(p);boot(a,p,tab='play');set_position(p,FIX['one_start'])
                        d=p.evaluate(TIMING,['ヒントを表示','.match-hints .tag','.match-hints [data-hint-rank]' if version=='r1n' else None]);results.append(dict(version=version,site='adult',trial=trial,**d));p.close()
                        p=browser.new_page(viewport={'width':390,'height':844},reduced_motion='reduce');k.boot(p);setup(p,k,0,1);ready(p)
                        d=p.evaluate(TIMING,['ヒント','.kid-pit.marked','.kid-pit.recommended' if version=='r1n' else None]);results.append(dict(version=version,site='kids',trial=trial,**d));p.close()
                    assert not a.errors,a.errors;assert not k.errors,k.errors
                finally:a.close();k.close()
        finally:browser.close();adult.ROOT=kids.ROOT=support.ROOT=ROOT
    print(json.dumps(results,ensure_ascii=False,indent=2))
    (ROOT/'evidence/win_hint_r1n/browser_before_after.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':run(sys.argv[1])
