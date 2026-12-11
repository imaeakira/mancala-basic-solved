import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {adultTreePosition,adultTreeAnalysis,adultOpeningChoices,adultPuzzleBest,researchPosition} from '../site/app.mjs';
import {moves,terminal,sum} from '../site/model.mjs';
import {Table} from '../site/data.mjs';
const research=JSON.parse(await readFile(new URL('../site/content/research.json',import.meta.url),'utf8'));
const sample=JSON.parse(await readFile(new URL('./fixtures/adult_r23/sample-tree.json',import.meta.url),'utf8'));
function adultGeneratedNode(tree,path){let node=tree.nodes[tree.root];for(const h of path){const id=node?.moves.find(a=>a.hole===Number(h))?.child;if(id===null||id===undefined)return null;node=tree.nodes[id]}return node||null;}
function localTable(){return new Table('local',{fetcher:async(url,{headers})=>{
 const path=url.split('/v2/')[1];let bytes;try{bytes=await readFile(new URL('../site/data/v2/'+path,import.meta.url))}catch{return new Response('',{status:404})}
 if(!headers.Range)return new Response(bytes);
 const [lo,hi]=headers.Range.match(/\d+/g).map(Number);return new Response(bytes.subarray(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${bytes.length}`}});
}})}
test('all 5,958 prepared result positions use their exact values without reading the remote table',()=>{
 let reads=0;const source=adultTreeAnalysis({actions(){reads++;throw Error('must not read')}});
 for(const [path,[,value,winning]] of Object.entries(research.tree)){
  const {board}=researchPosition(research.initial,path),prepared=moves(board).map(m=>({hole:m.hole,value:Number(winning.includes(String(m.hole+1)))}));
  const actual=source.get(board,prepared);assert.equal(actual.value,value);assert.equal(actual.pending,null);
  assert.deepEqual(actual.acts.map(a=>a.value),prepared.map(a=>a.value));
 }
 assert.equal(reads,0);
});
test('sample tree uses prepared nodes and continues beyond its leaf to an exact terminal with local v2 data',async()=>{
 const table=localTable(),source=adultTreeAnalysis(table),start=sample.nodes[sample.root].board,path=[];
 let afterLeaf=0,initialWinner=null;
 for(let n=0;n<100;n++){
  const pos=adultTreePosition(start,path),node=adultGeneratedNode(sample,path),prepared=node?.moves.map(a=>({hole:a.hole-1,value:a.value}));
  assert.equal(sum(pos.board)+sum(pos.goals),sum(start));
  const analysis=source.get(pos.board,prepared);if(analysis.pending)await analysis.pending;
  if(n===0)initialWinner=analysis.value===1?pos.turn:1-pos.turn;
  if(path.length>=sample.depth&&!terminal(pos.board))afterLeaf++;
  if(terminal(pos.board)!==null){assert.equal(terminal(pos.board)===1?pos.turn:1-pos.turn,initialWinner);assert.ok(path.length>sample.depth);assert.ok(afterLeaf);return}
  assert.ok(analysis.acts.every(a=>[0,1].includes(a.value)));assert.deepEqual(analysis.acts.map(a=>a.value),(await table.actions(pos.board)).map(a=>a.value));
  path.push(adultPuzzleBest(analysis.acts).hole+1);
 }
 assert.fail('test line did not terminate');
});
test('sixth opening ply without full table stays unknown; unknowns never become losing handoff answers',async()=>{
 const path='36151',pos=researchPosition(research.initial,path),node=research.tree[path],acts=moves(pos.board).map(m=>({...m,value:Number(node[2].includes(String(m.hole+1)))}));
 const next=researchPosition(research.initial,path+String(acts[0].hole+1)),source=adultTreeAnalysis(localTable()),a=source.get(next.board);
 assert.equal(a.acts,null);assert.ok(a.pending);await a.pending;assert.equal(a.value,null);assert.ok(a.acts.some(x=>x.value===null));
 const alternatives=adultOpeningChoices(a.acts,0,'strategy');assert.deepEqual(alternatives,a.acts);
});
test('winning side can pick every confirmed winning branch, opponent keeps all replies, and all mode keeps every move',()=>{
 const acts=[{hole:0,value:1},{hole:2,value:null},{hole:3,value:1},{hole:4,value:0}];
 assert.deepEqual(adultOpeningChoices(acts,0,'strategy'),[acts[0],acts[2]]);
 assert.deepEqual(adultOpeningChoices(acts,0,'strategy',1),[acts[0],acts[2]]);
 assert.equal(adultOpeningChoices(acts,1,'strategy'),acts);
 assert.equal(adultOpeningChoices(acts,0,'all'),acts);
 assert.deepEqual(adultOpeningChoices(null,0,'strategy'),[]);
});
test('pending requests belong to their own boards; revisits reuse, retries replace only the requested board',async()=>{
 const gates=[];let reads=0;const source=adultTreeAnalysis({actions(board){reads++;return new Promise(resolve=>gates.push({board,resolve}))}});
 const first=sample.nodes[sample.root].board,second=moves(first)[0].board,a=source.get(first),b=source.get(second);
 assert.equal(source.get(first),a);assert.equal(source.get(second),b);await Promise.resolve();assert.equal(reads,2);
 const pendingA=a.pending,pendingB=b.pending;gates[1].resolve(moves(second).map(m=>({...m,value:0})));await pendingB;
 assert.equal(b.value,0);assert.equal(a.acts,null);
 source.retry(first);const newA=source.get(first);await Promise.resolve();assert.notEqual(newA,a);assert.equal(reads,3);
 gates[0].resolve(moves(first).map(m=>({...m,value:0})));await pendingA;assert.equal(newA.acts,null);
 const newPending=newA.pending;gates[2].resolve(moves(first).map(m=>({...m,value:1})));await newPending;
 assert.equal(source.get(first),newA);assert.equal(newA.value,1);assert.equal(source.get(second),b);
});
test('reader rejection and missing values preserve legal manual exploration and allow retry',async()=>{
 const p=sample.nodes[sample.root].board;let reads=0;const source=adultTreeAnalysis({actions:async board=>{if(++reads===1)throw Error('offline');return moves(board).map(m=>({...m,value:1}))}});
 const failed=source.get(p);await failed.pending;assert.equal(failed.value,null);assert.equal(failed.acts.length,moves(p).length);assert.ok(failed.acts.every(x=>x.value===null&&x.reason.includes('offline')));
 source.retry(p);const next=source.get(p);await next.pending;assert.equal(next.value,1);
});
