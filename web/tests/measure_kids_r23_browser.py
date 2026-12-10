"""R22 versus R23, same deterministic actual child UI and delayed Range transport.
The perf_r1 fixture uses actual 0..20-stone tables and SYNTHETIC binary values
at higher layers. This is a performance comparison, not a game-solving proof.
No external requests. Fresh Chromium pages; real timers and real animations.
Use the same bridge on Windows and Linux for comparable timings.
"""
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/r23'
NAMES=('model.mjs','data.mjs','ai.mjs','config.mjs','kids-core.mjs','kids-coach.mjs','kids-art.mjs','kids.mjs')
FAKE='https://huggingface.co/datasets/test/perf-r1/resolve/'+'9'*40
MONITOR=r"""async ({turns,thinkMs,seed,side})=>{
 const sleep=ms=>new Promise(r=>setTimeout(r,ms));
 const clock=()=>performance.now(),visible=x=>x&&!x.hidden&&x.getClientRects().length>0;
 const samples=[],teacher=[],events=[];let prevRing='',prevMsg='',lastChange=clock(),seenGame=false,teacherMoves=0;
 const sampleDOM=()=>{
   const field=document.querySelector('.active-game');if(!field)return;
   const ring=[...field.querySelectorAll('.kid-pit .count')].map(x=>x.textContent).join(',');
   const msg=field.querySelector('.game-message span')?.textContent||'',now=clock();
   if(!seenGame){seenGame=true;lastChange=now;prevRing=ring;prevMsg=msg;return}
   if(msg!==prevMsg&&msg.includes('もりの せんせいが')&&msg.includes('くばるよ')){teacher.push(Math.round(now-lastChange));teacherMoves++}
   if(ring!==prevRing){lastChange=now;prevRing=ring}prevMsg=msg;
 };
 const observer=new MutationObserver(sampleDOM);observer.observe(document.body,{childList:true,characterData:true,attributes:true,subtree:true});
 let rng=seed;Math.random=()=>((rng=rng*16807%2147483647)/2147483647);
 const button=t=>[...document.querySelectorAll('button')].find(b=>b.textContent===t);
 const wait=async fn=>{const begin=clock();while(!fn()){if(clock()-begin>25000)throw Error('timeout waiting for UI: '+document.querySelector('.game-message')?.textContent);await sleep(10)}};
 const ready=()=>document.querySelector('.kid-pit.playable'),ended=()=>!!button('もういっかい！');
 const pick=()=>[...document.querySelectorAll('.kid-pit.playable')];
 document.querySelector('.home-options .home-card:nth-child(2)').click();document.querySelector('[data-opponent="3"]').click();document.querySelector('[data-size="3"]').click();document.querySelector(`[data-start-side="${side}"]`).click();
 // Equal setup dwell, as in a human selecting their opponent.
 await sleep(1000);button('はじめる！').click();sampleDOM();
 let maxUnknown=0;
 for(let i=0;i<turns;i++){
   await wait(()=>ready()||ended());if(ended())break;
   const start=clock(),r0=[...document.querySelectorAll('.kid-pit .count')].map(x=>+x.textContent),line=document.querySelector('.position-line');
   let pendingMs=0,unknownMs=0,previous=start,wasPending=false,wasUnknown=false;const tick=()=>{const now=clock();if(wasPending)pendingMs+=now-previous;if(wasUnknown)unknownMs+=now-previous;previous=now;wasPending=visible(line)&&line.textContent.includes('しらべている');wasUnknown=visible(line)&&line.textContent.includes('わからない')};
   tick();await wait(()=>{tick();return visible(line)&&['win','teacher-loss','wait'].includes(line.dataset.outcome)});tick();
   const resolved=clock();await sleep(thinkMs);const legal=pick(),h=legal[Math.floor(Math.random()*legal.length)],slot=Number(h.dataset.slot);samples.push({i,ring:r0,slot,analysis_ms:Math.round(resolved-start),visible_wait_ms:Math.round(pendingMs),transient_unknown_ms:Math.round(unknownMs)});h.click();
   // Avoid treating the old position as the next turn. All input is disabled during animation.
   await wait(()=>!ready()||ended()||[...document.querySelectorAll('.kid-pit .count')].map(x=>+x.textContent).join(',')!==r0.join(','));
 }
 await wait(()=>ready()||ended());observer.disconnect();await table.idle();
 return {samples,teacher_wait_ms:teacher,teacher_moves:teacherMoves,table_stats:table.stats,prefetch_limits:table.prefetchLimits,ended:ended()};
}"""

def bundle(version):
    text=[]
    for name in NAMES:
        path=ROOT/'site'/name
        if version=='before' and name in ('data.mjs','kids-coach.mjs','kids.mjs'):
            path=ROOT/'tests/fixtures/r23_before'/name
        code=path.read_text(encoding='utf-8')
        if name=='config.mjs':
            code=re.sub(r"export const DATA_BASE=.*?;",f'export const DATA_BASE={json.dumps(FAKE)};',code)
            code=re.sub(r"export const INDEX_BASE=.*?;","export const INDEX_BASE='./indexes/';",code)
            code=re.sub(r"export const INDEX_SOURCE=.*?;",f'export const INDEX_SOURCE={json.dumps(FAKE+"/v2/")};',code)
        if name=='kids.mjs':
            # Both variants use a fresh, identical memory-only cache (no persistence across trials).
            code=code.replace('new Table(DATA_BASE,{','new Table(DATA_BASE,{persistent:false,')
        text.append(re.sub(r'^import .*?;\s*$','',code,flags=re.M).replace('export ',''))
    return '\n'.join(text)

def summary(row):
    import statistics
    d=[x['visible_wait_ms'] for x in row['samples']];a=[x['analysis_ms'] for x in row['samples']];t=row['teacher_wait_ms']
    def stat(v):
        return {'n':len(v),'median_ms':round(statistics.median(v)) if v else None,'max_ms':max(v) if v else None,'over_300ms':sum(x>300 for x in v),'over_1000ms':sum(x>1000 for x in v),'total_ms':sum(v)}
    return {'child_visible':stat(d),'child_raw':stat(a),'teacher_gap':stat(t),'child_pending_ever':sum(x>0 for x in d),'transient_unknown_ms':sum(x['transient_unknown_ms'] for x in row['samples']),'table_stats':row['table_stats']}

def run():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--turns',type=int,default=12);parser.add_argument('--hop-ms',type=int,default=100);parser.add_argument('--think-ms',type=int,default=1000);parser.add_argument('--side',choices=['first','second','both'],default='both');args=parser.parse_args()
    OUT.mkdir(exist_ok=True,parents=True)
    server=subprocess.Popen(['node','tests/perf_r1_server.mjs',str(args.hop_ms),'--index-bundle'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
    try:
        endpoints=json.loads(server.stdout.readline());print('fixture',endpoints,flush=True)
        html=(ROOT/'site/index.html').read_text(encoding='utf-8').replace('<link rel="stylesheet" href="kids.css">','<style>'+(ROOT/'site/kids.css').read_text(encoding='utf-8')+'</style>').replace('<script type="module" src="kids.mjs"></script>','')
        def request(url,headers):
            if url.startswith(FAKE):target=endpoints['dataBase']+url[len(FAKE):]
            elif url.startswith(endpoints['cdn']+'/') or url.startswith(endpoints['remote']+'/'):target=url
            elif url.startswith('./indexes/'):target=endpoints['pages']+'/after/'+url[2:]
            elif url.startswith('./data/') or url.startswith('./early/'):
                path=ROOT/'site'/url[2:];raw=path.read_bytes();lo,hi=0,len(raw)-1;status=200;hd={}
                if 'Range' in headers:
                    lo,hi=map(int,headers['Range'].removeprefix('bytes=').split('-'));status=206;hd['Content-Range']=f'bytes {lo}-{hi}/{len(raw)}'
                data=raw[lo:hi+1];hd['Content-Length']=str(len(data));return {'status':status,'headers':hd,'body':base64.b64encode(data).decode('ascii'),'url':''}
            else:raise ValueError(f'unexpected request {url}')
            try:r=urllib.request.urlopen(urllib.request.Request(target,headers=headers),timeout=15)
            except urllib.error.HTTPError as e:r=e
            with r:return {'status':r.status,'headers':dict(r.headers.items()),'body':base64.b64encode(r.read()).decode('ascii'),'url':r.geturl()}
        results=[]
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium'),args=['--no-sandbox'])
            for side in (['first','second'] if args.side=='both' else [args.side]):
                pair=[]
                for version in ['before','after']:
                    p=b.new_page(viewport={'width':1366,'height':657},reduced_motion='no-preference');p.set_default_timeout(60000);p.expose_function('__fixture',request)
                    p.set_content(html)
                    p.evaluate('''()=>{const map=new Map([['mancala-kids-r3',JSON.stringify({teacherMet:true,sound:false,speed:'normal',speedVersion:2})]]);Object.defineProperty(window,'localStorage',{value:{getItem:k=>map.get(k)??null,setItem:(k,v)=>map.set(k,String(v))},configurable:true});window.fetch=async(url,opt={})=>{const headers=Object.fromEntries(new Headers(opt.headers||{}));if(headers.range){headers.Range=headers.range;delete headers.range}const r=await window.__fixture(String(url),headers);if(opt.signal?.aborted)throw new DOMException('Aborted','AbortError');const result=new Response(Uint8Array.from(atob(r.body),x=>x.charCodeAt(0)),{status:r.status,headers:r.headers});if(r.url)Object.defineProperty(result,'url',{value:r.url});return result}}''')
                    p.add_script_tag(content=bundle(version));p.wait_for_selector('.home-options')
                    row=p.evaluate(MONITOR,{'turns':args.turns,'thinkMs':args.think_ms,'seed':20261210,'side':side});p.close()
                    row.update(version=version,side=side,summary=summary(row));results.append(row);pair.append(row)
                    output={'fixture':'perf_r1 real low layers, synthetic high layers; same delayed Range bytes','hop_ms':args.hop_ms,'think_ms':args.think_ms,'max_child_turns':args.turns,'browser':b.version,'results':results}
                    (OUT/'wait_comparison.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8');print(version,side,row['summary'],flush=True)
                assert [x['ring']+[x['slot']] for x in pair[0]['samples']]==[x['ring']+[x['slot']] for x in pair[1]['samples']], 'before/after actual game diverged'
            b.close()
    finally:
        server.terminate();server.wait(timeout=10)

if __name__=='__main__':run()
