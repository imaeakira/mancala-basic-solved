import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {rankWinningHints} from '../site/ai.mjs';
import {Table} from '../site/data.mjs';
import {makeFixture, delayedHF, FIXTURE_BASE} from './perf_r1_support.mjs';

const {fixtures}=JSON.parse(await readFile(new URL('./fixtures/win_hint_r1n.json',import.meta.url),'utf8'));
// All positions here have 20 stones or fewer. The transport serves real bundled bits.
const fixture=await makeFixture({games:0});
async function start(board){
 const transport=delayedHF(fixture);
 const table=new Table(FIXTURE_BASE,{fetcher:transport.fetcher,prefetch:false,persistent:false,prefetchActions:false});
 const actions=await table.actions(board);
 transport.reset();
 return {table,actions,stats:transport.stats};
}
const auto={automatic:true};

test('通常の先読み中に比較を始めても、完了後の手動と同じ順位。比較による追加の遠隔要求はない',async()=>{
 const {board,scores}=fixtures.mixed;
 const control=await start(board);
 assert.equal(await rankWinningHints(board,control.actions,control.table),null);
 await control.table.prepare(board);
 const manual=await rankWinningHints(board,control.actions,control.table);
 assert.deepEqual(manual.map(x=>[x.hole,x.rank]),scores.map(x=>[x.hole,x.rank]));
 const {table,actions,stats}=await start(board);
 table.autoPrefetch=true;
 table.schedulePrepare(board,{delay:0});
 assert.deepEqual(await rankWinningHints(board,actions,table,auto),manual);
 const paths=s=>s.requests.map(r=>r.path+' '+r.range).sort();
 assert.ok(control.stats.calls>0);
 assert.deepEqual(paths(stats),paths(control.stats));
 console.log('R33 prefetch requests',control.stats.calls,stats.calls);
});

test('先読みで足りない時、未確認の手、読みの上限では★なし。新しい区画を取りに行かない',async()=>{
 for(const name of ['one_start','single','loss','bounded']){
  const {board}=fixtures[name],{table,actions,stats}=await start(board);
  assert.equal(await rankWinningHints(board,actions,table,auto),null,name);
  assert.equal(stats.calls,0,name);
 }
 const {board}=fixtures.mixed,{table,actions,stats}=await start(board);
 await table.prepare(board);
 const before=stats.calls;
 assert.equal(await rankWinningHints(board,actions.map((a,i)=>i?a:{...a,value:null}),table,auto),null);
 assert.equal(stats.calls,before);
});

test('同梱の区画が読めない時も通信を繰り返さず、部分順位を出さない',async()=>{
 const {board}=fixtures.one_start;
 async function trial(options){
  const calls=[];
  const {fetcher}=delayedHF(fixture);
  const table=new Table('./data',{persistent:false,fetcher:async (url,init)=>{
   calls.push(url);
   if(url.endsWith('/n10/A05_B05.dat'))return new Response('',{status:503});
   return fetcher(FIXTURE_BASE+url.slice('./data'.length),init);
  }});
  const actions=await table.actions(board);
  assert.equal(actions.filter(a=>a.value===1).length,2);
  assert.equal(await rankWinningHints(board,actions,table,options),null);
  await Promise.all([...table.inflight.values()].map(x=>x.task.catch(()=>{})));
  assert.equal(calls.filter(x=>x.endsWith('/n10/A05_B05.dat')).length,1);
  return calls.sort();
 }
 assert.deepEqual(await trial(auto),await trial());
});
