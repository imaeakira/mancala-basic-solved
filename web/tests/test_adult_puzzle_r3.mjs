import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {adultPuzzleRoot,adultPuzzleBest,adultPuzzleValue,adultPuzzleAdvance} from '../site/app.mjs';
import {moves,terminal,sum,moveKind,replay,sow} from '../site/model.mjs';
import {Table} from '../site/data.mjs';
const puzzles=JSON.parse(await readFile(new URL('../site/content/puzzles.json',import.meta.url),'utf8')).puzzles;
function localTable(){return new Table('local',{fetcher:async(url,{headers})=>{
 const path=url.split('/v2/')[1];let b;try{b=await readFile(new URL('../site/data/v2/'+path,import.meta.url))}catch{return new Response('',{status:404})}
 if(!headers.Range)return new Response(b);
 const [lo,hi]=headers.Range.match(/\d+/g).map(Number);return new Response(b.subarray(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${b.length}`}});
}})}
test('全同梱問題・全初手から、v2 の実表による最善手で終局まで進み、初手の値と実際の勝敗が一致',async()=>{
 const table=localTable();let lines=0,steps=0,extra=0,passed=0;
 for(const q of puzzles){const root=adultPuzzleRoot(q);assert.deepEqual(root.acts.map(a=>a.value),(await table.actions(root.board)).map(a=>a.value));
  for(const first of root.acts){let pos=root,action=first;const history=[];let n=0;
   while(action){const previous=pos;history.push(action.hole);pos=adultPuzzleAdvance(pos,action.hole,'test');assert.equal(pos.entry.kind,moveKind(action));assert.equal(sum(pos.board)+sum(pos.goals),q.stones);assert.equal(pos.entry.value,action.value);if(action.same)extra++;else passed++;
    const r=replay(root.board,0,history);assert.deepEqual(pos.board,r.board);assert.equal(pos.turn,r.turn);assert.deepEqual(previous.board,previous===root?q.board:previous.board);assert.ok(++n<500);steps++;
    if(terminal(pos.board)!==null){const winner=terminal(pos.board)===1?pos.turn:1-pos.turn;assert.equal(winner,first.value===1?0:1);action=null;break}
    pos.acts=await table.actions(pos.board);assert.ok(pos.acts.every(a=>a.value===0||a.value===1));action=adultPuzzleBest(pos.acts);assert.ok(action);assert.equal(action.value,adultPuzzleValue(pos.acts));
   }lines++;
  }
 }
 assert.ok(extra&&passed);console.log(`${puzzles.length} questions / ${lines} first choices / ${steps} plies; ${extra} same-turn, ${passed} pass`);
});
test('部分的な未確認：確認済み勝ちだけは選べるが、負けと未確認だけでは最善も勝敗も断定しない',async()=>{
 const ms=moves(puzzles[0].board),u=ms.map(m=>({...m,value:null})),partial=u.map((m,i)=>({...m,value:i===0?0:null}));
 assert.equal(adultPuzzleBest(u),null);assert.equal(adultPuzzleValue(u),null);assert.equal(adultPuzzleBest(partial),null);assert.equal(adultPuzzleValue(partial),null);
 const known=u.map((m,i)=>({...m,value:i===1?1:null}));assert.equal(adultPuzzleBest(known).hole,known[1].hole);assert.equal(adultPuzzleValue(known),1);
 const loss=u.map(m=>({...m,value:0}));assert.equal(adultPuzzleBest(loss).hole,loss[0].hole);assert.equal(adultPuzzleValue(loss),0);
 const s=adultPuzzleRoot(puzzles[0]);s.acts=u;const next=adultPuzzleAdvance(s,u[0].hole);assert.equal(next.entry.value,null);assert.equal(next.acts,null);
 const table=localTable(),large=[2,2,2,2,2,2,2,2,2,2,2,2];const unavailable=await table.actions(large);assert.ok(unavailable.every(a=>a.value===null));assert.equal(adultPuzzleBest(unavailable),null);assert.equal(adultPuzzleValue(unavailable),null);
});
test('問題の旧形式のまま検証：不正な答えや子盤を拒否、巻き戻した盤から別の手を選べる',()=>{
 const q=puzzles[0];const root=adultPuzzleRoot(q),old=JSON.stringify(root);for(const a of root.acts){const next=adultPuzzleAdvance(root,a.hole);assert.deepEqual(next.board,sow(q.board,a.hole).board);assert.equal(JSON.stringify(root),old)}
 const bad=structuredClone(q);bad.actions[0].board[0]++;assert.throws(()=>adultPuzzleRoot(bad),/不正/);const missing=structuredClone(q);missing.actions.pop();assert.throws(()=>adultPuzzleRoot(missing),/不正/);
});
