import test from 'node:test';
import assert from 'node:assert/strict';
import {INITIAL,sow,replay,moves,terminal,sum} from '../site/model.mjs';
import {adultMatchRecord,adultRestoreMatch,ADULT_MATCH_STORAGE_KEY,adultRandomStart} from '../site/app.mjs';

test('R17 match record reconstructs the committed state, undo history and both goals',()=>{
 let seed=1731;const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
 let checks=0;
 for(let game=0;game<80;game++){
  const start=game%2?adultRandomStart({min:12,max:20,rng}).board:[...INITIAL];
  let board=start,turn=game%2,goals=[0,0],history=[],initialTurn=turn;
  const human=game%2,level=game%5;
  while(terminal(board)===null){
   const raw=JSON.parse(JSON.stringify(adultMatchRecord({start,initialTurn,human,level,history})));
   const restored=adultRestoreMatch(raw);
   assert.deepEqual(restored.board,board);assert.equal(restored.turn,turn);assert.deepEqual(restored.goals,goals);
   assert.deepEqual(restored.history,history);assert.equal(restored.human,human);assert.equal(restored.level,level);
   assert.equal(restored.nextHuman,human);assert.equal(restored.nextLevel,level);assert.equal(sum(board)+sum(goals),sum(start));
   const legal=moves(board),m=legal[Math.floor(rng()*legal.length)];
   history.push({board,turn,hole:m.hole,goals:goals.slice()});goals[turn]+=m.goals[0];goals[1-turn]+=m.goals[1];board=m.board;if(!m.same)turn=1-turn;
   if(terminal(board)===null){const next=adultRestoreMatch(adultMatchRecord({start,initialTurn,human,level,history}));assert.deepEqual(next.mark,[m.same?m.last:(m.last+7)%14]);}
   checks++;
  }
  assert.throws(()=>adultRestoreMatch(adultMatchRecord({start,initialTurn,human,level,history})),/終局済み/);
 }
 assert.ok(checks>1000);console.log('R17 replayed committed states:',checks);
});

test('R17 invalid/terminal records are not resumable, exported game format stays separate',()=>{
 const base={version:1,rules:'mancala-basic-48',start:[...INITIAL],initialTurn:0,human:0,level:2,moves:[3]};
 assert.equal(ADULT_MATCH_STORAGE_KEY,'mancala-adult-match-v1');
 assert.deepEqual(adultRestoreMatch(base).board,replay(base.start,0,[2]).board);
 for(const bad of [null,{...base,version:0},{...base,rules:'other'},{...base,human:2},{...base,level:5},{...base,level:'1'},{...base,initialTurn:3},{...base,start:[1]},{...base,moves:[0]},{...base,moves:[3,3]},{...base,start:[0,0,0,0,0,1,1,0,0,0,0,0],moves:[6]}])assert.throws(()=>adultRestoreMatch(bad));
 assert.throws(()=>adultRestoreMatch({...base,start:[0,0,0,0,0,1,1,0,0,0,0,0],moves:[6,1]}),/終局後/);
});
