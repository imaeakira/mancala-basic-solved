"""Compare the base ZIP and this site in native Chromium, without external traffic.
Usage: python tests/measure_kids_r33.py path/to/mancala_kids_r33_base.zip
"""
import json
import sys
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import sync_playwright
import adult_r27_support as support
import kids_r20_support as kids
import test_adult_r10_browser as adult
from test_adult_visual_browser import launch
from hint_r33b_support import wait_ranks, WATCHDOG_MS
from test_kids_r33_browser import GEOMETRY, SIZES, OUT

ROOT=Path(__file__).resolve().parents[1]
# Keep the same HTTP Range reader. Delay only one data response needed by the star.
INIT="""(()=>{
 const fetchData=window.fetch;
 window.reads=[];window.external=0;
 window.fetch=async (url,options)=>{
   const u=new URL(url,location.href);
   if(u.origin!==location.origin){window.external++;throw Error('external')}
   if(u.pathname.includes('/data/'))reads.push(u.pathname);
   const response=await fetchData(url,options);
   if(window.slow && u.pathname.endsWith('/n10/A05_B05.dat')){
     await new Promise(r=>setTimeout(r,600));window.returned=true;
   }
   return response;
 };
 localStorage.setItem('mancala-kids-always-hint-v1','true');
 localStorage.setItem('mancala-kids-r3',JSON.stringify({sound:false,speed:'instant',speedVersion:2}));
 Math.random=()=>0;
})()"""
WATCH="""([adult,slow,next])=>{
 window.slow=slow;
 const green=adult?'.game-stage .pit.win':'.kid-pit.marked';
 const star=adult?'.match-hints [data-hint-rank="1"]':'.kid-pit.recommended';
 const mark=()=>performance.now();
 const state=window.timing={green:null,star:null,startReads:reads.length};
 let start=next?null:mark();
 const observer=new MutationObserver(()=>{
   if(start===null){if(!document.querySelector('.kid-pit.playable'))return;start=mark()}
   if(state.green===null&&document.querySelector(green))state.green=mark()-start;
   const best=document.querySelector(star);
   if(best){state.star=mark()-start;state.slot=+(best.dataset.slot??best.dataset.hole);observer.disconnect()}
 });
 observer.observe(document.body,{attributes:true,subtree:true,childList:true});
 if(adult){
   const mode=document.querySelector('.match-settings select:has(option[value="always"])');
   mode.value='always';mode.dispatchEvent(new Event('change',{bubbles:true}));
 }else document.querySelector(next?'.kid-pit[data-slot="0"]':'.home-card.primary').click();
}"""


def measure(browser,kind,host,slow,baseline=False):
    p=browser.new_page(viewport=dict(width=390,height=844),has_touch=True,reduced_motion='reduce')
    p.add_init_script(INIT)
    is_adult=kind=='adult'
    if is_adult:
        support.install_fixture_route(p)
        host.boot(p)
        support.position_fixture(p,dict(start=[1]*12,initialTurn=0,human=0,moves=[]))
        support.open_match_settings(p)
    else:
        p.goto(host.url)
    # Historical ZIPs lack a completion marker. For their delayed trial,
    # observe all original hint reads settling before recording the screen.
    if baseline and slow:
        p.evaluate('''async()=>{
            const {Table}=await import('./data.mjs'), read=Table.prototype.hintValue;
            window.outstanding=0;
            Table.prototype.hintValue=async function(...args){
                window.outstanding++;
                try{return await read.apply(this,args)}finally{window.outstanding--}
            };
        }''')
    result={}
    for next_turn in [False,True] if not (is_adult or slow) else [False]:
        p.evaluate(WATCH,[is_adult,slow,next_turn])
        if not baseline:
            wait_ranks(p,kind)
        elif slow:
            p.wait_for_function('()=>!!window.returned && window.outstanding===0',timeout=WATCHDOG_MS)
        else:
            p.wait_for_function('()=>Number.isFinite(window.timing?.star)',timeout=WATCHDOG_MS)
        t=p.evaluate('()=>{const {startReads,...times}=window.timing;return {...times,reads:reads.length-startReads}}')
        assert t['green'] is not None
        if not slow or not baseline:
            assert t['slot']==(4 if next_turn else 0)
        for field in ['green','star']:
            if t[field] is not None:
                t[field]=round(t[field],2)
        result['next' if next_turn else 'first']=t
    result['requests']=p.evaluate('reads.length')
    if slow:
        p.get_by_role('button',name='再取得' if is_adult else 'ヒント',exact=True).click()
        target='.match-hints [data-hint-rank="1"]' if is_adult else '.kid-pit.recommended'
        if not baseline:
            wait_ranks(p,kind)
        p.locator(target).first.wait_for(timeout=WATCHDOG_MS)
        result['after_click']=p.locator(target).evaluate_all('xs=>xs.map(e=>+(e.dataset.slot??e.dataset.hole))')
        result['total_after_click']=p.evaluate('reads.length')
    result['external']=p.evaluate('window.external')
    assert result['external']==0
    p.close()
    return result


def geometry(browser,host):
    p=browser.new_page(reduced_motion='reduce')
    p.add_init_script(INIT)
    p.goto(host.url)
    rows={}
    for w,h in SIZES+[(768,1024),(1024,768)]:
        p.set_viewport_size(dict(width=w,height=h))
        p.evaluate('()=>document.fonts.ready.then(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))')
        rows[w]=p.locator('.home-card').evaluate_all(GEOMETRY)
    p.close()
    return rows


def run(base):
    results={'base':{},'r33':{}}
    with TemporaryDirectory() as tmp, ZipFile(base) as archive, sync_playwright() as pw:
        for name in archive.namelist():
            if name.startswith('site/') and '..' not in Path(name).parts:
                archive.extract(name,tmp)
        browser=launch(pw)
        hosts={}
        homes={}
        try:
            for version,root in [('base',Path(tmp)),('r33',ROOT)]:
                kids.ROOT=adult.ROOT=root
                hosts[version]={'kids':kids.KidsBrowser(),'adult':adult.AdultHarness()}
                homes[version]=geometry(browser,hosts[version]['kids'])
            for w,rows in homes['base'].items():
                assert len(rows)==8
                for a,b in zip(rows,homes['r33'][w],strict=True):
                    if a['title']=='なかま・ずかん' and w<=620:
                        assert all(abs(d)<0.1 for d in b['dy'])
                        assert {**a,'dy':b['dy']}==b,(w,a,b)
                    else:
                        assert a==b,(w,a,b)
            for i in range(10):  # 9 ordinary runs, 1 controlled delay
                for version in (['base','r33'] if i%2==0 else ['r33','base']):
                    support.ROOT=Path(tmp) if version=='base' else ROOT
                    for kind,host in hosts[version].items():
                        row=measure(browser,kind,host,i==9,baseline=version=='base')
                        results[version].setdefault(kind,[]).append(row)
                        assert not host.errors,host.errors
        finally:
            for pair in hosts.values():
                for host in pair.values():
                    host.close()
            kids.ROOT=adult.ROOT=support.ROOT=ROOT
            browser.close()
    for version,pair in results.items():
        for kind,rows in pair.items():
            for stage in rows[0].keys() & {'first','next'}:
                print(version,kind,stage,{k:round(median(r[stage][k] for r in rows[:-1]),2) for k in ('green','star','reads')})
            print(version,kind,'600ms',rows[-1])
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'measure.json').write_text(json.dumps(dict(trials=results,home=homes),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    run(sys.argv[1])
