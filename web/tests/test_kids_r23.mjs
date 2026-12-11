import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {Table} from '../site/data.mjs';
import {INITIAL,moves,terminal} from '../site/model.mjs';
import {adultChooseOpponent} from '../site/app.mjs';
import {kidActions,kidChoose,notebookEvidence,reviewEvidence} from '../site/kids-coach.mjs';
const fetcher=async(url,opt={})=>{
 const p=String(url).replace(/^https:\/\/test.invalid\//,'');
 let b;try{b=await readFile(new URL('../site/'+p,import.meta.url))}catch{return new Response('',{status:404})}
 const match=new Headers(opt.headers).get('Range')?.match(/^bytes=(\d+)-(\d+)$/);
 if(!match)return new Response(b,{headers:{'Content-Length':String(b.length)}});
 const lo=+match[1],hi=+match[2];return new Response(b.subarray(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${b.length}`,'Content-Length':String(hi+1-lo)}});
};
const make=()=>new Table('https://test.invalid/data/',{fetcher,fallbackBase:null,earlyBase:'https://test.invalid/early/',earlyMin:45,persistent:false,prefetch:false});
test('R23 actual 48-stone bundled start: table evidence survives early/fallback naming; no rule-only, excerpt or unknown notes',async()=>{
 const t=make(),a=await kidActions(INITIAL,t);
 assert.deepEqual(a.map(x=>x.value),[0,0,1,0,0,0]);
 assert.ok(a.every(x=>x.tableVerified===true&&x.reason.includes('序盤の同梱表')));
 assert.deepEqual(notebookEvidence(INITIAL,a,0),{hole:0,wins:[2]});
 assert.deepEqual(reviewEvidence(a,0),{hole:0,wins:[2]});
 assert.equal(notebookEvidence(INITIAL,a.map(x=>({...x,tableVerified:false})),0),null);
 assert.equal(notebookEvidence(INITIAL,a.map(x=>x.hole===0?{...x,value:null}:x),0),null);
 const offline=new Table('https://test.invalid/missing/',{fetcher,persistent:false,prefetch:false});
 const excerpt=await kidActions(Array(12).fill(2),offline);assert.equal(notebookEvidence(Array(12).fill(2),excerpt,0),null);
 const board=[0,0,0,0,0,1,1,0,0,0,0,0],rule=await kidActions(board,t);
 assert.ok(rule.length&&rule.every(x=>!x.tableVerified));
 assert.equal(notebookEvidence(board,rule,5),null);
});
test('R28 teacher uses the same raw table as adult master, not child-only hint evidence',async()=>{
 const t=make();let b=Array(12).fill(1),compared=0;
 for(let i=0;i<40&&terminal(b)===null;i++){
  const expected=await adultChooseOpponent(b,4,t,()=>.375);
  assert.deepEqual(await kidChoose(b,4,t,()=>.375),expected);compared++;
  b=moves(b)[i%moves(b).length].board;
 }
 assert.ok(compared>=5);
 // The 24-stone excerpt still helps the child, but cannot certify the shared AI.
 const offline=new Table('https://test.invalid/missing/',{fetcher,persistent:false,prefetch:false});
 const p=Array(12).fill(2);assert.ok((await kidActions(p,offline)).every(a=>a.value!==null));
 const result=await kidChoose(p,4,offline,()=>.375);
 assert.deepEqual(result,await adultChooseOpponent(p,4,offline,()=>.375));assert.equal(result.exact,false);
});
test('R23 child-controlled preparation does not let a completed old analysis start a new generation; adult default unchanged',async()=>{
 for(const prefetchActions of [false,true]){
  const t=new Table('https://test.invalid/data/',{fetcher,persistent:false,prefetch:false,prefetchActions});t.autoPrefetch=true;
  const calls=[];t.schedulePrepare=(...a)=>calls.push(a);
  await kidActions(Array(12).fill(1),t);
  assert.equal(calls.length,prefetchActions?1:0);
 }
});
