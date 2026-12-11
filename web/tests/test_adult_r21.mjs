import test from 'node:test';
import assert from 'node:assert/strict';
import {advancedSearch,advancedFallback,chooseMove} from '../site/ai.mjs';
import {adultChooseOpponent,adultAdvancedSearch,adultFreeAdvance} from '../site/app.mjs';
import {kidChoose} from '../site/kids-coach.mjs';
import {moves,sow,INITIAL,terminal} from '../site/model.mjs';

test('all three paths share the same advanced search, including rejected reads',async()=>{
 assert.equal(adultAdvancedSearch,advancedSearch);
 const ps=[INITIAL,Array(12).fill(3),[0,1,0,0,2,0,1,3,0,1,0,0]];
 for(const p of ps){
  const expected=advancedSearch(p).move;
  const fail={actions:async()=>{throw Error('offline')}};
  const unknown={actions:async b=>moves(b).map(m=>({...m,value:null,reason:'offline'}))};
  for(const t of [fail,unknown,{actions:async()=>[]}]){
   const a=await adultChooseOpponent(p,3,t);assert.deepEqual(a.move,expected);
   const master=await adultChooseOpponent(p,4,t),teacher=await kidChoose(p,4,t);
   assert.deepEqual(master,teacher);assert.deepEqual(master,advancedFallback(p));assert.equal(master.exact,false);assert.match(master.note,/上級の読みで代行/);
  }
  const partiallyKnown={actions:async b=>moves(b).map((m,i)=>({...m,value:i===0?1:null}))};
  assert.equal((await chooseMove(p,3,partiallyKnown)).move.hole,moves(p)[0].hole);
 }
});

test('relative model data with fixed physical free-board seats',()=>{
 let seed=179;const rand=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
 for(let g=0;g<60;g++){
  let state={board:INITIAL,goals:[0,0],turn:0},fixed=INITIAL.slice(),goals=[0,0];
  for(let ply=0;terminal(state.board)===null;ply++){
   assert.ok(ply<600);const ms=moves(state.board),m=ms[Math.floor(rand()*ms.length)],turn=state.turn;
   // Independent physical-ring distributor, no orientation flip.
   const ring=[...fixed.slice(0,6),goals[0],...fixed.slice(6),goals[1]],start=m.hole+7*turn,k=ring[start];ring[start]=0;
   for(let j=1;j<=k;j++)ring[(start+j)%14]++;
   fixed=[...ring.slice(0,6),...ring.slice(7,13)];goals=[ring[6],ring[13]];
   state=adultFreeAdvance(state,m);assert.equal(state.turn,m.same?turn:1-turn);
   assert.deepEqual(state.turn?[...state.board.slice(6),...state.board.slice(0,6)]:state.board,fixed);
   assert.deepEqual(state.turn?state.goals.slice().reverse():state.goals,goals);
  }
 }
});
