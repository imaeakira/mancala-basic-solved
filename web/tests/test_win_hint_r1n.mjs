import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';
import {Table} from '../site/data.mjs';
import {moves,terminal,actionValue} from '../site/model.mjs';
import {rankWinningHints,chooseMove,WIN_HINT_LIMITS} from '../site/ai.mjs';
import {hintAdvice} from '../site/kids-coach.mjs';
const report=JSON.parse(await readFile(new URL('./fixtures/win_hint_r1n.json',import.meta.url),'utf8'));
const root=new URL('../site/data/v2/',import.meta.url);
function reader({remote=false,fail=()=>false,delay=0}={}){
 const calls=[];const table=new Table(remote?'https://huggingface.co/datasets/test/resolve/'+'1'.repeat(40):'./data',{persistent:false,prefetch:false,fetcher:async(url,opt)=>{
  calls.push(url);if(fail(url))throw Error('offline');if(delay)await new Promise(r=>setTimeout(r,delay));
  const path=url.split('/v2/')[1];let b;try{b=await readFile(new URL(path,root))}catch{return new Response('',{status:404})}
  const range=opt.headers.Range;if(!range)return new Response(b);const [lo,hi]=range.match(/\d+/g).map(Number);
  return new Response(b.subarray(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${b.length}`}});
 }});return {table,calls};
}
function closeScores(actual,expected){if(!expected){assert.equal(actual,null);return}assert.ok(actual);assert.equal(actual.length,expected.length);for(const [i,x] of actual.entries()){const y=expected[i];assert.equal(x.hole,y.hole);assert.equal(x.rank,y.rank);assert.equal(x.count,y.count);for(const k of ['worst','mean'])assert.ok(Math.abs(x[k]-y[k])<1e-12,`${k}: ${x[k]} != ${y[k]}`)}}
test('独立Pythonの同梱表の実局面：単独・全負け・差・同率・連続着手・平均と最悪の逆転・上限',async()=>{
 for(const [name,f] of Object.entries(report.fixtures)){
  const {table}=reader();const acts=await table.actions(f.board);assert.deepEqual(acts.filter(x=>x.value===1).map(x=>x.hole),f.wins,name);closeScores(await rankWinningHints(f.board,acts,table),f.scores);
 }
 const f=report.fixtures.mixed;assert.ok(moves(f.board).some(m=>m.same&&f.wins.includes(m.hole)));assert.ok(moves(f.board).some(m=>!m.same&&f.wins.includes(m.hole)));
});
test('根・先の手の未確認、読み上限、通信待ちで部分順位を出さない',async()=>{
 const f=report.fixtures.one_start,{table}=reader();const a=await table.actions(f.board);
 assert.equal(await rankWinningHints(f.board,a.map((m,i)=>i===1?{...m,value:null}:m),table),null);
 assert.equal(await rankWinningHints(f.board,a,{hintValue:async()=>null}),null);
 let n=0;assert.equal(await rankWinningHints(f.board,a,{hintValue:async p=>++n===1?null:table.hintValue(p,new Set(),24)}),null);
 const before=performance.now();assert.equal(await rankWinningHints(f.board,a,{hintValue:()=>new Promise(()=>{})}),null);assert.ok(performance.now()-before<WIN_HINT_LIMITS.ms+1500);
});
test('遠隔表の冷えた区画には追加通信ゼロ、温まった区画では同じ値',async()=>{
 const f=report.fixtures.one_start,{table,calls}=reader({remote:true});const a=await table.actions(f.board);const old=calls.length;
 await rankWinningHints(f.board,a,table);assert.equal(calls.length,old);
 // Warm all necessary boards using existing ordinary lookups, then rank without new I/O.
 const exact=reader().table;await exact.actions(f.board);const queried=[];closeScores(await rankWinningHints(f.board,a,{hintValue:async(p,b,l)=>{queried.push(p);return exact.hintValue(p,b,l)}}),f.scores);
 await Promise.all(queried.map(p=>table.lookup(p)));const warmed=calls.length;closeScores(await rankWinningHints(f.board,a,table),f.scores);assert.equal(calls.length,warmed);
});
test('相手の手の選択と紫の既存方針は独立したまま',async()=>{
 const {table}=reader(),f=report.fixtures.one_start,a=await table.actions(f.board);const before=await chooseMove(f.board,3,table,()=>0);await rankWinningHints(f.board,a,table);const after=await chooseMove(f.board,3,table,()=>0);assert.deepEqual(after,before);
 const loss=report.fixtures.loss.board,acts=await table.actions(loss),old=await hintAdvice(acts,table);assert.equal(await rankWinningHints(loss,acts,table),null);assert.deepEqual(await hintAdvice(acts,table),old);
});
// Reproducible I/O / elapsed data. Each trial is a fresh table; initial hint
// and optional comparison are timed separately. No external access.
test('実同梱表の冷間／温間の読み数と追加時間',async()=>{
 const rows=[];
 for(const key of ['one_start','midgame','mixed','mean_conflict'])for(let i=0;i<3;i++){
  const f=report.fixtures[key],{table,calls}=reader();let t=performance.now();const a=await table.actions(f.board);const primaryMs=performance.now()-t,primaryReads=calls.length;t=performance.now();const r=await rankWinningHints(f.board,a,table);const rankMs=performance.now()-t,additionalReads=calls.length-primaryReads;assert.ok(r,key);const cold=calls.length;t=performance.now();closeScores(await rankWinningHints(f.board,a,table),f.scores);rows.push({key,primaryMs,primaryReads,rankMs,additionalReads,warmMs:performance.now()-t,warmReads:calls.length-cold});
 }
 console.log('HINT_MEASURE '+JSON.stringify(rows));
});
