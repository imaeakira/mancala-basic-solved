"""Late rankings on the four match paths. Real browser, game turns and bundled bits."""
import json
import sys
from playwright.sync_api import sync_playwright
from adult_r27_support import install_fixture_route, match_select, open_match_settings
from hint_r33b_support import PANELS, WATCHDOG_MS, wait_ranks
from kids_r20_support import ROOT, KidsBrowser
from test_adult_r10_browser import AdultHarness
from test_adult_visual_browser import launch
from test_kids_r20_teacher_browser import patch_table
from test_kids_r21_browser import ready, ring
from test_kids_r29_browser import click, toggle
from test_kids_r33_browser import NEXT, holes
from test_win_hint_r1n_browser import FIX, adult_ranks, set_position

OUT = ROOT/'evidence/r33b'
BRIDGE = '--bridge' in sys.argv
# The first value is already verified when held. Other reads can finish.
# The missing case withholds the same position even on a memory-only check.
PROBE = """const read=target.hintValue;
const trace=window.__r33b={queries:0};
let heldKey;
async function hold(){
 trace.heldAt=performance.now();
 await new Promise(done=>{trace.release=done});
 trace.releasedAt=performance.now();
}
target.hintValue=async function(p,...args){
 const first=++trace.queries===1;
 if(first)heldKey=p.join(',');
 const value=await read.call(this,p,...args);
 // Simulate one miss while the existing prefetch is still running.
 // Only a memory-only lookup after idle() can recover this verified value.
 if(prefetch&&p.join(',')===heldKey){
  if(first){
   this.autoPrefetch=true;
   this.idle=hold;
   return null;
  }
  return trace.releasedAt!=null&&args[1]===0?value:null;
 }
 if(first&&delay)await hold();
 return missing&&p.join(',')===heldKey?null:value;
};
const start=()=>{
 trace.start=performance.now();
 const observer=new MutationObserver(()=>{
  const now=performance.now();
  if(trace.green==null&&document.querySelector(adult?'.game-stage .pit.win':'.kid-pit.marked')){
   trace.green=now-trace.start;
  }
  const best=document.querySelector(adult?'.match-hints [data-hint-rank="1"]':'.kid-pit.recommended');
  if(best){
   trace.star=now-trace.start;
   if(trace.releasedAt!=null)trace.afterRelease=now-trace.releasedAt;
   observer.disconnect();
  }
 });
 observer.observe(document.body,{subtree:true,childList:true,attributes:true});
};
document.addEventListener(adult&&automatic?'change':'click',start,{capture:true,once:true});
"""


def prepare(page, host, site, automatic):
    if site=='kids':
        host.boot(page)
        page.locator('.home-card.primary').click()
        ready(page)
        if automatic:
            toggle(page,False).click()
            wait_ranks(page,'kids')
        else:
            page.locator('.kid-pit[data-slot="0"]').click()
            ready(page)
            assert not holes(page,'marked')
    else:
        install_fixture_route(page)
        host.boot(page)
        set_position(page,FIX['one_start'])
        if automatic:
            open_match_settings(page)


def trigger(page,site,automatic):
    if site=='kids':
        if automatic:
            page.locator('.kid-pit[data-slot="0"]').click()
        else:
            click(page,'ヒント')
    elif automatic:
        match_select(page,'ヒント表示','always')
    else:
        click(page,'ヒントを表示')


def check_green(page,site):
    if site=='kids':
        board=ring(page)
        assert board[:6]+board[7:13]==NEXT
        assert holes(page,'marked')==[1,4]
    else:
        assert page.locator('.game-stage .pit.win').evaluate_all(
            'xs=>xs.map(x=>+x.dataset.hole).sort((a,b)=>a-b)')==FIX['one_start']['wins']


def trial(browser,host,site,automatic,mode):
    width=360 if site=='kids' else 320
    page=browser.new_page(viewport={'width':width,'height':800},has_touch=True,reduced_motion='reduce')
    requests=[]
    page.on('request',lambda r:requests.append(r.url) if '/data/' in r.url else None)
    prepare(page,host,site,automatic)
    delay=8500 if mode=='held' else 550 if mode in ('missing','prefetch') else 0
    options=[site=='adult',automatic,delay,mode=='missing',mode=='prefetch']
    patch_table(page,host,'const [adult,automatic,delay,missing,prefetch]='+json.dumps(options)+';'+PROBE)
    if mode=='cpu20':
        session=page.context.new_cdp_session(page)
        session.send('Emulation.setCPUThrottlingRate',{'rate':20})
    trigger(page,site,automatic)
    if delay:
        # This is a controlled pause, not the deadline of a display assertion.
        page.wait_for_function("""ms=>window.__r33b?.heldAt!=null &&
            performance.now()-window.__r33b.heldAt>=ms""",arg=delay,timeout=WATCHDOG_MS)
        check_green(page,site)
        assert page.locator(PANELS[site]).get_attribute('data-hint-rank-state')=='pending'
        assert page.locator('.kid-pit.recommended,.match-hints [data-hint-rank]').count()==0
        if site=='kids':
            assert page.get_by_role('button',name='ヒント',exact=True).is_enabled()
        page.evaluate('()=>window.__r33b.release()')
    final=wait_ranks(page,site,'unavailable' if mode=='missing' else 'ready')
    check_green(page,site)
    if site=='kids':
        best=holes(page,'recommended')
        assert best==([] if mode=='missing' else [4])
    else:
        if mode=='missing':
            assert not page.locator('.match-hints [data-hint-rank]').count()
            assert '★' not in page.locator('.game-stage .board').inner_text()
        else:
            adult_ranks(page,FIX['one_start'])
        best=page.locator('.match-hints [data-hint-rank="1"]').evaluate_all('xs=>xs.map(e=>+e.dataset.hole)')
    t=page.evaluate("""()=>{const {queries,green,star,afterRelease,heldAt,releasedAt}=window.__r33b;
       return {queries,green,star,afterRelease,hold:heldAt==null?0:releasedAt-heldAt}}""")
    assert t['green']>=0 and t['hold']>=delay,t
    if mode!='missing':
        assert t['star']>=t['green'],t
        if delay:
            assert t.get('afterRelease') is not None and t['afterRelease']>=0,t
    else:
        assert t.get('star') is None,t
    row=dict(site=site,automatic=automatic,mode=mode,width=width,state=final,
             best=[i+1 for i in best],requests=None if BRIDGE else len(requests),
             **{k:round(v,1) for k,v in t.items() if v is not None})
    page.close()
    print('PASS',row,flush=True)
    return row


def bounded(browser,host):
    # A real position beyond the search limit. All four wins must stay green.
    p=browser.new_page(viewport={'width':320,'height':800},reduced_motion='reduce')
    install_fixture_route(p)
    host.boot(p)
    f=FIX['bounded']
    set_position(p,f)
    click(p,'ヒントを表示')
    wait_ranks(p,'adult','unavailable')
    assert p.locator('.game-stage .pit.win').evaluate_all(
        'xs=>xs.map(e=>+e.dataset.hole).sort((a,b)=>a-b)')==f['wins']
    assert not p.locator('.match-hints [data-hint-rank]').count()
    assert '★' not in p.locator('.game-stage .board').inner_text()
    p.close()
    print('PASS bounded, four winning moves and no rank',flush=True)


def run():
    hosts={'kids':KidsBrowser(BRIDGE),'adult':AdultHarness(BRIDGE)}
    rows=[]
    try:
        with sync_playwright() as pw:
            b=launch(pw)
            for site,host in hosts.items():
                reference=trial(b,host,site,False,'normal')
                rows.append(reference)
                for mode in ('cpu20','held','prefetch','missing'):
                    for automatic in (False,True):
                        row=trial(b,host,site,automatic,mode)
                        if mode!='missing':
                            assert row['best']==reference['best']
                        assert row['queries']==reference['queries']+int(mode in ('prefetch','missing'))
                        assert row['requests']==reference['requests']
                        rows.append(row)
                if site=='adult':
                    bounded(b,host)
                assert not host.errors,host.errors
            b.close()
    finally:
        for host in hosts.values():
            host.close()
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'slow.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    run()
