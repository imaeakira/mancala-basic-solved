import assert from 'node:assert/strict';
import {test} from 'node:test';
import {Table} from '../site/data.mjs';
import {INITIAL} from '../site/model.mjs';

const ticks=async()=>{for(let i=0;i<20;i++)await Promise.resolve()};
const reply=()=>new Response(new Uint8Array(16),{status:206,headers:{'Content-Range':'bytes 0-15/16'}});

test('preparing a hint starts all six siblings before awaiting the first one',async()=>{
  const t=new Table('memory',{persistent:false,prefetch:false}),pending=[];
  t.lookup=(p,{_work})=>new Promise(resolve=>pending.push({p,work:_work,resolve}));
  const prepared=t.prepare(INITIAL,{depth:0});
  await ticks();
  try{
    assert.equal(pending.length,6,'Serial child reads leave the final legal move cold');
    assert.equal(new Set(pending.map(x=>x.work.budget)).size,1,'All siblings share one finite budget');
  }finally{for(const x of pending)x.resolve({value:1,reason:'test'})}
  await prepared;
});

test('six pending speculative requests leave six immediate foreground slots',async()=>{
  const pending=[],t=new Table('memory',{persistent:false,prefetch:false,fetcher:(url)=>new Promise(resolve=>pending.push({url,resolve}))});
  const budget={requests:0,bytes:0};
  const back=Array.from({length:6},(_,i)=>t.range(`b${i}`,0,16,16,{generation:t.prefetchGeneration,budget,promoted:false}));
  const backSettled=Promise.allSettled(back);await ticks();assert.equal(pending.length,6);
  const front=Array.from({length:6},(_,i)=>t.range(`f${i}`,0,16,16));
  const frontSettled=Promise.allSettled(front);await ticks();
  try{
    assert.equal(pending.length,12,'A real hint must not wait for six unrelated prefetches');
    assert.equal(t.activeBackground,6);assert.equal(t.activeForeground,6);assert.equal(t.activeRequests,12);
    assert.equal(budget.requests,6);
  }finally{for(const x of pending)x.resolve(reply())}
  assert.ok((await backSettled).every(x=>x.status==='fulfilled'));
  assert.ok((await frontSettled).every(x=>x.status==='fulfilled'));
  assert.equal(t.activeRequests,0);assert.equal(t.activeBackground,0);assert.equal(t.activeForeground,0);
});

test('simultaneous starts cannot overspend the shared speculative budget',async()=>{
  let calls=0;
  const t=new Table('memory',{persistent:false,prefetch:false,prefetchRequests:3,fetcher:async()=>{calls++;return reply()}});
  const budget={requests:0,bytes:0};
  const results=await Promise.allSettled(Array.from({length:6},(_,i)=>t.range(`b${i}`,0,16,16,{generation:t.prefetchGeneration,budget,promoted:false})));
  assert.equal(calls,3);assert.equal(budget.requests,3);assert.equal(budget.bytes,48);
  assert.equal(results.filter(x=>x.status==='fulfilled').length,3);
  assert.ok(results.filter(x=>x.status==='rejected').every(x=>x.reason.code==='PREFETCH_STOP'));
  assert.equal(t.activeRequests,0);
});
