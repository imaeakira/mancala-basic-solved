// Run: node tests/measure_perf_r1.mjs --hop-ms 100 --think-ms 2000 --turns 12
// The fixture is a transport simulation, NOT the public Hugging Face table.
import assert from 'node:assert/strict';
import {writeFile,mkdir} from 'node:fs/promises';
import {Table as Before} from './fixtures/perf_r1/data_before.mjs';
import {Table as After} from '../site/data.mjs';
import {chooseMove as chooseBefore} from './fixtures/perf_r1/ai_before.mjs';
import {chooseMove as chooseAfter} from '../site/ai.mjs';
import {moves,terminal,sum,INITIAL} from '../site/model.mjs';
import {makeFixture,delayedHF,FIXTURE_BASE,FIXTURE_LOCAL,timing,summary} from './perf_r1_support.mjs';

const args=process.argv.slice(2),arg=(name,fallback)=>{const i=args.indexOf(name);return i<0?fallback:args[i+1];};
const hopMs=+arg('--hop-ms',100),thinkMs=+arg('--think-ms',2000),animationMs=+arg('--animation-ms',700),turns=+arg('--turns',12),output=arg('--output','evidence/perf_r1/latency.json');
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const fixture=await makeFixture({games:2,maxPlies:80}),rows=fixture.boards;
const out={fixture:'real dense 0..20; SYNTHETIC valid binary values in 21..48, never game data',clock:'Node performance.now; simulated redirect waits',hop_ms:hopMs,first_response_hops:3,reused_cdn_hops:1,think_ms:thinkMs,animation_ms:animationMs,browser_startup:'not measured by this Node test',cold:[],gameplay:[],created_utc:new Date().toISOString()};
const sig=actions=>actions.map(x=>[x.hole,x.value,!!x.absent]);
const options=(net,extra={})=>({...net,timeout:8000,persistent:false,fallbackBase:FIXTURE_LOCAL,fallbackMax:20,...extra});
const samples=[48,44,40,36,30,24,20,12].map(n=>rows.find(x=>x.stones<=n&&x.stones>n-5)).filter(Boolean);

for(const [index,row] of samples.entries()){
  const pair=[];
  for(const [name,Reader] of [['before',Before],['after',After]]){
    const net=delayedHF(fixture,{hopMs}),table=new Reader(FIXTURE_BASE,options(net,{prefetch:false}));
    const first=await timing(()=>table.actions(row.board)),warm=await timing(()=>table.actions(row.board));
    pair.push(sig(first.value));out.cold.push({sample:index,stones:row.stones,version:name,cold_ms:Math.round(first.ms),warm_ms:Math.round(warm.ms),calls:net.stats.calls,hops:net.stats.hops,bytes:net.stats.bytes,max_active:net.stats.maxActive});
  }
  assert.deepEqual(pair[1],pair[0]);
}

// Same recorded legal positions for both readers. At each position a preceding
// exact analysis triggers automatic prefetch. Allow equal think/animation time.
// These are explicitly warm-flow measurements, not an instant cold-click claim.
for(const [name,Reader,choose] of [['before',Before,chooseBefore],['after',After,chooseAfter]]){
  const net=delayedHF(fixture,{hopMs}),table=new Reader(FIXTURE_BASE,options(net,{prefetch:name==='after'}));
  const samples=[];
  const remoteRows=rows.filter(x=>x.stones>20);
  const selected=remoteRows.filter((x,i)=>i%Math.max(1,Math.floor(remoteRows.length/turns))===0).slice(0,turns);
  for(const [turn,row] of selected.entries()){
    let p=row.board;
    const prep=await timing(()=>table.actions(p));
    await sleep(thinkMs);
    const human=moves(p)[turn%moves(p).length];
    if(terminal(human.board)!==null)continue;
    const ai=await timing(()=>choose(human.board,4,table,()=>.375));
    assert.ok(ai.value.move&&ai.value.exact,'fixture must yield an exact AI move');
    p=ai.value.move.board;
    await sleep(animationMs);
    const hint=await timing(()=>table.actions(p));
    samples.push({turn,stones:sum(human.board),prepare_ms:Math.round(prep.ms),ai_ms:Math.round(ai.ms),hint_ms:Math.round(hint.ms),hole:ai.value.move.hole,hint_values:sig(hint.value)});
  }
  out.gameplay.push({version:name,ai:summary(samples.map(x=>x.ai_ms)),hint:summary(samples.map(x=>x.hint_ms)),calls:net.stats.calls,hops:net.stats.hops,bytes:net.stats.bytes,max_active:net.stats.maxActive,samples});
}
assert.deepEqual(out.gameplay[1].samples.map(x=>[x.hole,x.hint_values]),out.gameplay[0].samples.map(x=>[x.hole,x.hint_values]));
await mkdir(new URL('../evidence/perf_r1/',import.meta.url),{recursive:true});
await writeFile(output,JSON.stringify(out,null,2)+'\n','utf8');
console.log(JSON.stringify({parameters:{hopMs,thinkMs,animationMs,turns},cold:out.cold,gameplay:out.gameplay.map(({samples,...rest})=>rest),output},null,2));
