// Independent integration checks: demand promotion, budgets and optional indexes.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {Table} from '../site/data.mjs';
import {Table as Before} from './fixtures/perf_r1/data_before.mjs';

const BASE='https://huggingface.co/datasets/test/review/resolve/'+'c'.repeat(40);
const ROOT=new URL('../site/data/v2/',import.meta.url);
const P=[0,1,0,2,0,1,0,0,1,0,1,2];
const signature=xs=>xs.map(m=>({hole:m.hole,value:m.value,board:m.board,same:m.same,absent:!!m.absent}));
const deferred=()=>{let resolve;const promise=new Promise(r=>{resolve=r;});return {promise,resolve};};
function files({before=async()=>{},localStatus=200}={}){
  const calls=[];
  const fetcher=async(url,options={})=>{
    const text=String(url),local=text.startsWith('./indexes/'),path=local?text.slice('./indexes/'.length):text.split('/v2/')[1];
    calls.push({url:text,path,local,range:new Headers(options.headers).get('Range')});
    await before({url:text,path,local,range:calls.at(-1).range});
    if(local&&localStatus!==200)return new Response('',{status:localStatus});
    const bytes=await readFile(new URL(path,ROOT));
    const match=new Headers(options.headers).get('Range')?.match(/^bytes=(\d+)-(\d+)$/);
    const lo=match?+match[1]:0,hi=match?+match[2]+1:bytes.length;
    return new Response(bytes.subarray(lo,hi),{status:match?206:200,headers:{'Content-Length':String(hi-lo),...(match?{'Content-Range':`bytes ${lo}-${hi-1}/${bytes.length}`}:{})}});
  };
  return {fetcher,calls};
}

test('foreground takes over a canceled and budget-exhausted speculative read without unknown values',async()=>{
  const entered=deferred(),release=deferred();let held=false;
  const network=files({before:async({path})=>{if(path.endsWith('.idx')&&!held){held=true;entered.resolve();await release.promise;}}});
  const table=new Table(BASE,{fetcher:network.fetcher,prefetch:false,persistent:false,prefetchRequests:1,prefetchBytes:65536});
  await table.manifest();
  const speculative=table.prepare(P,{depth:0});
  await entered.promise;
  // Cancel the generation while its shared index is in flight. A real hint
  // then needs the same data, so both the generation and budget gates must
  // yield to the foreground request.
  table.prefetchGeneration++;
  const demand=table.actions(P);
  release.resolve();
  const [actual]=await Promise.all([demand,speculative]);
  const old=files(),expected=await new Before(BASE,{fetcher:old.fetcher}).actions(P);
  assert.deepEqual(signature(actual),signature(expected));
  assert.ok(actual.every(x=>x.value===0||x.value===1));
  assert.equal(table.stats.prefetchRequests,1);
  assert.equal(table.activeRequests,0);
});

test('per-generation and per-minute speculative limits stop remote work but never real hints',async()=>{
  const network=files();let now=1000;
  const table=new Table(BASE,{fetcher:network.fetcher,now:()=>now,prefetch:false,persistent:false,prefetchRequests:2,prefetchPerMinute:2});
  await table.manifest();
  await table.prepare(P);
  assert.ok(table.stats.prefetchRequests<=2);
  const before=network.calls.length;
  await table.prepare([1,0,1,2,0,0,1,1,0,1,0,1]);
  assert.equal(network.calls.length,before,'same minute cannot exceed quota');
  const actions=await table.actions(P);
  assert.ok(actions.every(x=>x.value===0||x.value===1));
  assert.equal(table.activeRequests,0);
  now+=60000;
  await table.prepare([1,0,1,2,0,0,1,1,0,1,0,1]);
  assert.ok(table.prefetchWindow.requests<=2);
});

test('local indexes require exact source identity; a missing index falls back to remote once',async()=>{
  const good=files(),table=new Table(BASE,{fetcher:good.fetcher,prefetch:false,persistent:false,indexBase:'./indexes/',indexSource:BASE+'/v2/'});
  const expected=await table.lookup(P);
  assert.equal(expected.value,0);
  assert.equal(good.calls.filter(x=>x.path.endsWith('.idx')&&!x.local).length,0);
  assert.equal(good.calls.filter(x=>x.path.endsWith('.idx')&&x.local).length,1);
  const mismatch=files(),other=new Table(BASE,{fetcher:mismatch.fetcher,prefetch:false,persistent:false,indexBase:'./indexes/',indexSource:BASE.replace(/c{40}$/,'d'.repeat(40))+'/v2/'});
  assert.equal((await other.lookup(P)).value,expected.value);
  assert.equal(mismatch.calls.filter(x=>x.local).length,0);
  const missing=files({localStatus:404}),fallback=new Table(BASE,{fetcher:missing.fetcher,prefetch:false,persistent:false,indexBase:'./indexes/',indexSource:BASE+'/v2/'});
  assert.equal((await fallback.lookup(P)).value,expected.value);
  fallback.cache.clear();
  assert.equal((await fallback.lookup(P)).value,expected.value);
  assert.equal(missing.calls.filter(x=>x.local).length,1);
});
