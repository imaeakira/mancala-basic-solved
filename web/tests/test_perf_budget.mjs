import assert from 'node:assert/strict';
import {test} from 'node:test';
import {Table} from '../site/data.mjs';
import {INITIAL,moves} from '../site/model.mjs';
import {makeFixture,delayedHF,FIXTURE_BASE} from './perf_r1_support.mjs';

const fixture=await makeFixture({games:1,maxPlies:48});
const options=net=>({...net,prefetch:false,persistent:false,timeout:3000});
const known=actions=>actions.length&&actions.every(x=>x.value===0||x.value===1);
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));

test('speculation has independent per-run / per-minute request and byte bounds',async()=>{
  let clock=1000;
  const net=delayedHF(fixture),t=new Table(FIXTURE_BASE,{...options(net),now:()=>clock,prefetchRequests:3,prefetchBytes:1048576,prefetchPerMinute:4});
  await t.manifest();net.reset();
  const a=await t.prepare(INITIAL);
  assert.ok(a.requests<=3);assert.ok(a.bytes<=1048576);
  assert.ok(net.stats.calls<=3);
  for(const move of moves(INITIAL))await t.prepare(move.board);
  assert.ok(t.stats.prefetchRequests<=4);assert.ok(net.stats.calls<=4);
  const before=net.stats.calls;await t.prepare(INITIAL);assert.equal(net.stats.calls,before);
  // Foreground requests are never throttled by speculative quotas.
  assert.ok(known(await t.actions(INITIAL)));
  const counted=t.stats.prefetchRequests;clock+=60000;
  await t.prepare(moves(INITIAL)[5].board);assert.ok(t.stats.prefetchRequests>counted);
});

test('a byte budget smaller than a dense page stops without marking it absent',async()=>{
  const net=delayedHF(fixture),t=new Table(FIXTURE_BASE,{...options(net),prefetchBytes:32});
  await t.manifest();net.reset();
  const p=fixture.boards.find(row=>row.stones<=36&&row.stones>=30).board;
  const result=await t.prepare(p);
  assert.ok(result.bytes<=32);assert.ok(net.stats.bytes<=32);
  const acts=await t.actions(p);assert.ok(known(acts));assert.ok(!acts.some(x=>x.absent));
});

test('foreground joins exhausted speculative manifest without unknown or deadlock',async()=>{
  const net=delayedHF(fixture,{hopMs:1}),t=new Table(FIXTURE_BASE,{...options(net),prefetchRequests:0});
  const [prepared,acts]=await Promise.all([t.prepare(INITIAL),t.actions(INITIAL)]);
  assert.equal(prepared.requests,0);assert.ok(known(acts));
});

test('foreground promotes a speculative chunk and can exceed that speculative budget',async()=>{
  const net=delayedHF(fixture,{hopMs:10}),t=new Table(FIXTURE_BASE,{...options(net),prefetchRequests:1});
  await t.manifest();
  const p=moves(INITIAL)[0].board,background=t.prepare(INITIAL,{depth:0});
  await pause(5);
  const actual=await t.lookup(p);
  await background;
  assert.notEqual(actual.value,null);assert.ok(t.stats.prefetchRequests<=1);
  assert.equal(t.requestQueue.length,0);
});

test('429 stops queued speculation and all remote requests until the shared deadline',async()=>{
  let clock=1000,rate=false,calls=0;
  const net=delayedHF(fixture),fetcher=async(url,opts)=>{
    calls++;
    return rate?new Response('',{status:429,headers:{'Retry-After':'2'}}):net.fetcher(url,opts);
  };
  const t=new Table(FIXTURE_BASE,{...options(net),fetcher,now:()=>clock});
  await t.manifest();rate=true;
  await t.prepare(INITIAL);const stopped=calls;
  assert.match(t.busy(),/混んでいます/);
  await t.prepare(INITIAL);const acts=await t.actions(INITIAL);
  assert.equal(calls,stopped);assert.ok(acts.some(x=>x.value===null));
  clock+=2000;rate=false;
  assert.ok(known(await t.actions(INITIAL)));assert.equal(t.busy(),'');
});

test('hidden and Save-Data contexts do not start background requests',async()=>{
  const doc=Object.getOwnPropertyDescriptor(globalThis,'document'),nav=Object.getOwnPropertyDescriptor(globalThis,'navigator');
  try{
    const net=delayedHF(fixture),t=new Table(FIXTURE_BASE,options(net));
    Object.defineProperty(globalThis,'document',{configurable:true,value:{hidden:true}});
    await t.prepare(INITIAL);assert.equal(net.stats.calls,0);
    Object.defineProperty(globalThis,'document',{configurable:true,value:{hidden:false}});
    Object.defineProperty(globalThis,'navigator',{configurable:true,value:{connection:{saveData:true}}});
    await t.prepare(INITIAL);assert.equal(net.stats.calls,0);
    // These are optimizations, not a prohibition on requesting a real answer.
    assert.ok(known(await t.actions(INITIAL)));
  }finally{
    if(doc)Object.defineProperty(globalThis,'document',doc);else delete globalThis.document;
    if(nav)Object.defineProperty(globalThis,'navigator',nav);else delete globalThis.navigator;
  }
});

test('foreground range coalescing retains exact bytes and never exceeds 256 KiB',async()=>{
  const raw=Uint8Array.from({length:400000},(_,i)=>i%251),requests=[];
  const t=new Table('memory',{persistent:false,prefetch:false,fetcher:async(url,opt)=>{
    const [lo,hi]=opt.headers.Range.match(/\d+/g).map(Number);requests.push([lo,hi]);
    return new Response(raw.slice(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${raw.length}`}});
  }});
  const ranges=[[0,500],[520,1000],[260000,270000],[270000,300000]];
  const got=await Promise.all(ranges.map(([lo,hi])=>t.queueRange('x.dat',lo,hi,raw.length,null)));
  got.forEach((bytes,i)=>assert.deepEqual(bytes,raw.slice(...ranges[i])));
  assert.equal(requests.length,2);assert.ok(requests.every(([lo,hi])=>hi-lo+1<=262144));
});

test('dense indices are fetched once across different chunks in one block',async()=>{
  const net=delayedHF(fixture),t=new Table(FIXTURE_BASE,options(net));await t.manifest();
  const b=t.blocks.get('16,16');net.reset();
  await t.chunk(b,0);await t.chunk(b,3);await t.chunk(b,7);
  assert.equal(net.stats.requests.filter(x=>x.path.endsWith('.idx')).length,1);
  assert.equal(net.stats.requests.filter(x=>x.path.endsWith('.dat')).length,3);
});

test('local index sidecar is used only for its exact immutable source',async()=>{
  for(const matched of [true,false]){
    const net=delayedHF(fixture);let locals=0;
    const t=new Table(FIXTURE_BASE,{...options(net),indexBase:'https://local.test/indexes/',indexSource:FIXTURE_BASE+(matched?'/v2/':'/data/'),fetcher:async(url,opt)=>{
      if(!url.startsWith('https://local.test/'))return net.fetcher(url,opt);
      locals++;const path=url.split('/indexes/')[1],file=await fixture.get(path);
      return new Response(file.slice(0,file.length),{status:200,headers:{'Content-Length':String(file.length)}});
    }});
    await t.manifest();const block=t.blocks.get('16,16');await t.chunk(block,3);
    assert.equal(locals,matched?1:0);assert.equal(t.stats.indexHits,matched?1:0);
  }
});

test('bad optional local index falls through to remote and is not probed repeatedly',async()=>{
  const net=delayedHF(fixture);let locals=0;
  const t=new Table(FIXTURE_BASE,{...options(net),indexBase:'https://local.test/indexes/',indexSource:FIXTURE_BASE+'/v2/',fetcher:async(url,opt)=>{
    if(!url.startsWith('https://local.test/'))return net.fetcher(url,opt);
    locals++;return new Response('',{status:404});
  }});
  await t.manifest();const block=t.blocks.get('16,16');
  assert.ok((await t.chunk(block,1)).length);t.cache.clear();assert.ok((await t.chunk(block,2)).length);
  assert.equal(locals,1);
});

test('prefetch byte bounds include the small-file HTTP 200 fallback',async()=>{
  let calls=0;
  const raw=new Uint8Array(1000);
  const t=new Table('memory',{persistent:false,prefetch:false,prefetchBytes:64,fetcher:async()=>{
    calls++;return new Response(raw,{status:200,headers:{'Content-Length':'1000'}});
  }});
  const work={generation:t.prefetchGeneration,budget:{requests:0,bytes:0},promoted:false};
  await assert.rejects(t.range('small.dat',0,16,1000,work),error=>error.code==='PREFETCH_STOP');
  assert.equal(calls,0);
  // Ordinary foreground requests keep the original small-200 compatibility.
  assert.equal((await t.range('small.dat',0,16,1000)).length,16);assert.equal(calls,1);
});
