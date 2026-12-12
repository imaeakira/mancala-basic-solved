"""Compare natural (uncontrolled) motion on R5 base ZIP and R2, same Chromium.
Run: python tests/measure_adult_visual.py --base /path/to/mancala_site_r5_base.zip [--bridge] [--chrome]
The program measures click-to-next-human-turn or terminal state in the browser,
not Python polling/Playwright round trip; no timing thresholds are asserted.
"""
import argparse, hashlib, json, re, sys, tempfile, threading, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer
from statistics import median
from playwright.sync_api import sync_playwright, expect
from test_adult_visual_browser import ROOT, OUT, BRIDGE, Quiet, launch, sow, terminal, INITIAL
from adult_r27_support import install_fixture_route, position_fixture, open_match_settings
BASE_SHA='6b0ad22801ac75e2bae529ee92ef7060a43fbfa1904979c97618b33359df6748'
MODULES=('model.mjs','data.mjs','ai.mjs','config.mjs','app.mjs')
FIXTURES=[('opening_4',INITIAL,2),('long_47',(0,47,0,0,0,0,1,0,0,0,0,0),1),('ai_chain',(1,6,6,1,6,6,5,4,4,0,5,1),1)]

def measure(b,site,repeats):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(site)))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{server.server_port}/';p=b.new_page(viewport={'width':1280,'height':900},reduced_motion='no-preference');errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    native_requests=[];p.on('request',lambda r:native_requests.append(r.url))
    try:
        legacy='function importGame(' in (site/'app.mjs').read_text(encoding='utf-8')
        if not legacy:install_fixture_route(p)
        if BRIDGE:
            def http(path,headers):
                target=urllib.parse.urljoin(url,path);assert target.startswith(url),target
                try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=5)
                except urllib.error.HTTPError as e:r=e
                with r:return dict(status=r.status,headers=dict(r.headers.items()),body=list(r.read()))
            p.expose_function('__http',http)
            html=(site/'adult.html').read_text(encoding="utf-8").replace('<link rel="stylesheet" href="style.css">','<style>'+(site/'style.css').read_text(encoding="utf-8")+'</style>').replace('<script type="module" src="app.mjs"></script>','')
            p.set_content(html);p.evaluate("() => {location.hash='play';window.fetch=async(path,opt={})=>{const r=await window.__http(path,opt.headers||{});return new Response(Uint8Array.from(r.body),{status:r.status,headers:r.headers})}}")
            p.add_script_tag(content='\n'.join(re.sub(r'^import .*?;\s*$', '',(site/n).read_text(encoding="utf-8"),flags=re.M).replace('export ','') for n in MODULES))
        else:p.goto(url+'adult.html#play')
        expect(p.locator('#coverage')).to_be_hidden();expect(p.locator('#coverage')).to_have_text('');p.evaluate('Math.random=()=>0');open_match_settings(p);p.get_by_label('演出の速さ').select_option('normal');p.get_by_role('button',name='音：オン').click()
        def import_board(start):
            record=dict(version=1,rules='mancala-basic-48',start=list(start),initialTurn=0,human=0,moves=[])
            if legacy:
                p.locator('#page input[type=file]').set_input_files({'name':'fixture.json','mimeType':'application/json','buffer':json.dumps(record).encode()})
                expect(p.locator('.status')).to_contain_text('読み込みました')
            else:position_fixture(p,record)
            expect(p.locator('.board .pit:enabled').first).to_be_enabled()
        def click_and_measure(h,board,turn,goals):
            assert turn==0
            # Observe before the click. Only the stable final ready/terminal DOM
            # completes the sample, even if intermediate frames are missed.
            p.evaluate('''()=>{window.__waitResult=null;const page=document.querySelector('#page');let t=null;const before=page.querySelectorAll('.history span').length;
              function onClick(e){if(!e.target.closest('.board .pit:enabled'))return;t=performance.now();page.removeEventListener('click',onClick,true)}
              page.addEventListener('click',onClick,true);
              const obs=new MutationObserver(()=>{if(t===null)return;const n=page.querySelectorAll('.history span').length;if(n>before&&!page.querySelector('.board.sowing')&&(page.querySelector('.board .pit:enabled')||page.querySelector('.game-stage.finished'))){window.__waitResult={ms:performance.now()-t,moves:n-before};obs.disconnect()}});
              obs.observe(page,{childList:true,subtree:true,attributes:true,attributeFilter:['class','disabled']});}''')
            p.locator(f'.board [data-slot="{h}"]').click();p.wait_for_function('window.__waitResult!==null',timeout=60000);result=p.evaluate('window.__waitResult')
            ns=[];holes=[]
            while True:
                ns.append(board[h]);holes.append(h);board,same,last,g=sow(board,h);goals[turn]+=g[0];goals[1-turn]+=g[1];turn=turn if same else 1-turn
                if terminal(board) is not None or turn==0:break
                h=next(i for i in range(6) if board[i])
            expected=list(board[:6])+[goals[turn]]+list(board[6:])+[goals[1-turn]]
            actual=p.locator('.board [data-slot]').evaluate_all('xs=>xs.sort((a,b)=>+a.dataset.slot-+b.dataset.slot).map(x=>+x.dataset.count)')
            assert actual==expected and result['moves']==len(ns),(actual,expected,result,ns)
            result.update(ms=round(result['ms'],1),stone_counts=ns,holes=holes)
            return result,board,turn,goals
        results={}
        for name,start,h in FIXTURES:
            samples=[]
            for _ in range(repeats):
                import_board(start);sample,*_=click_and_measure(h,start,0,[0,0]);samples.append(sample)
            results[name]={'samples':samples,'median_ms':round(median(x['ms'] for x in samples),1),'max_ms':max(x['ms'] for x in samples)}
            print(name,results[name],flush=True)
        import_board(INITIAL);board=INITIAL;turn=0;goals=[0,0];samples=[]
        while terminal(board) is None:
            h=next(i for i in range(6) if board[i]);sample,board,turn,goals=click_and_measure(h,board,turn,goals);samples.append(sample);assert len(samples)<250
        results['full_game']={'samples':samples,'median_ms':round(median(x['ms'] for x in samples),1),'max_ms':max(x['ms'] for x in samples),'total_moves':sum(x['moves'] for x in samples),'winner':turn if terminal(board)==1 else 1-turn}
        print('full_game',results['full_game'],flush=True)
        assert not errors,errors;assert all(x.startswith(url) or x.startswith(('data:','blob:','about:')) for x in native_requests),native_requests
        return results
    finally:p.close();server.shutdown();server.server_close();thread.join()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',required=True,type=Path);parser.add_argument('--bridge',action='store_true');parser.add_argument('--chrome',action='store_true');parser.add_argument('--repeats',default=2,type=int);args=parser.parse_args();assert args.repeats>0
    assert hashlib.sha256(args.base.read_bytes()).hexdigest()==BASE_SHA,'base SHA-256 mismatch'
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        with zipfile.ZipFile(args.base) as z:
            # Only known site paths from the hash-checked archive, no extraction outside tmp.
            for info in z.infolist():
                if info.filename.startswith('site/'):z.extract(info,tmp)
        b=launch(pw)
        try:
            result={'browser':b.version,'mode':'bridge' if BRIDGE else 'direct','viewport':[1280,900],'speed':'normal','cpu_throttle':1,'audio':False,'repeats':args.repeats}
            for key,path in [('R1',Path(tmp)/'site'),('R2',ROOT/'site')]:
                print(key,flush=True);result[key]=measure(b,path,args.repeats)
            for name in result['R1']:
                assert [x['stone_counts'] for x in result['R1'][name]['samples']]==[x['stone_counts'] for x in result['R2'][name]['samples']]
            (OUT/'before_after.json').write_text(json.dumps(result,indent=2)+'\n', encoding='utf-8');print('PASS identical game/AI paths in both versions',flush=True)
        finally:b.close()
if __name__=='__main__':main()
