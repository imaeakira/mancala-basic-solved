import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {researchPosition,adultPuzzleAdvance,adultPuzzleBest,adultPuzzleValue} from '../site/app.mjs';
import {moves,sum,sow,terminal} from '../site/model.mjs';
const d=JSON.parse(readFileSync(new URL('../site/content/research.json',import.meta.url),'utf8'));
test('all research paths replay to legal normalized positions, conserve stones and match child values',()=>{
 for(const [path,[seat,value,winning]] of Object.entries(d.tree)){
  const {board,turn,goals}=researchPosition(d.initial,path);assert.equal(turn+1,seat);assert.equal(sum(board)+sum(goals),12*d.initial);
  const legal=moves(board),acts=legal.map(m=>({...m,value:Number(winning.includes(String(m.hole+1)))}));
  assert.equal(value,legal.length?adultPuzzleValue(acts):terminal(board));
  for(const a of acts){const child=path+String(a.hole+1);if(path.length>=d.depth)continue;
   const [cs,cv]=d.tree[child];const pos=adultPuzzleAdvance({board,turn,goals,acts},a.hole);
   const expected=researchPosition(d.initial,child);assert.deepEqual(pos.board,expected.board);assert.equal(pos.turn,expected.turn);assert.deepEqual(pos.goals,expected.goals);assert.equal(a.value,cs===seat?cv:1-cv);
  }
 }
});
test('strategy covers every reply, chooses a confirmed winning move and never asserts shortest',()=>{
 for(const [path,h] of Object.entries(d.strategy)){
  const [seat,v,w]=d.tree[path],{board}=researchPosition(d.initial,path);const legal=moves(board);
  if(h)assert.ok(v===1&&w.includes(String(h)));
  if(path.length<d.depth)for(const a of legal.filter(m=>!h||m.hole===h-1))assert.ok(path+String(a.hole+1) in d.strategy);
 }
 assert.equal(adultPuzzleBest([{hole:1,value:0},{hole:2,value:null}]),null);
});
