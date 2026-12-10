import assert from 'node:assert/strict';
import {test} from 'node:test';
import {Table} from '../site/data.mjs';
import {readFile} from 'node:fs/promises';

// Use actual bundled bytes. Do not depend on a machine completing storage
// initialization in a particular number of milliseconds.
const base='https://huggingface.co/datasets/test/cache-budget/resolve/'+'a'.repeat(40);
const board=[1,1,1,1,1,1,1,1,1,1,1,1];
function network(){
 let calls=0;
 const fetcher=async(url,opt={})=>{
  calls++;
  const path=String(url).split('/v2/').at(-1);
  const data=await readFile(new URL('../site/data/v2/'+path,import.meta.url));
  const range=new Headers(opt.headers).get('Range');
  if(!range)return new Response(data,{status:200,headers:{'Content-Length':String(data.length)}});
  const [,a,b]=/^bytes=(\d+)-(\d+)$/.exec(range),lo=Number(a),hi=Number(b)+1;
  return new Response(data.subarray(lo,hi),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi-1}/${data.length}`,'Content-Length':String(hi-lo)}});
 };
 return {fetcher,get calls(){return calls}};
}
const signature=a=>a.map(x=>[x.hole,x.value]);
test('R24: unresolved optional initialization uses network with the default bounded wait', {timeout:5000},async()=>{
 const normal=network(),late=network();
 const expected=await new Table(base,{fetcher:normal.fetcher,persistent:false,prefetch:false}).actions(board);
 const table=new Table(base,{fetcher:late.fetcher,persistent:false,prefetch:false});
 table.persistenceReady=new Promise(()=>{});
 const result=await table.actions(board);
 assert.deepEqual(signature(result),signature(expected));assert.ok(result.every(x=>x.value===0||x.value===1));assert.ok(late.calls>0);assert.equal(table.stats.persistentHits,0);
});
test('R24: storage denied during real Table initialization still returns exact network answers', {timeout:5000},async()=>{
 const net=network();let opens=0;
 const table=new Table(base,{fetcher:net.fetcher,prefetch:false,persistenceOptions:{indexedDB:{open(){opens++;throw new Error('denied')}}}});
 assert.ok(await table.persistenceReady);const result=await table.actions(board);
 assert.equal(opens,1);assert.ok(net.calls>0);assert.ok(result.every(x=>x.value===0||x.value===1));assert.equal(table.stats.persistentHits,0);
});
