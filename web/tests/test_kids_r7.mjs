import assert from 'node:assert/strict';
import {test} from 'node:test';
import {moves,sow,terminal} from '../site/model.mjs';
import {lastLanding,planMove,loadProgress,saveProgress,rememberMistake,forgetMistake,recordChallenge,recordWin,starCount,NOTE_LIMIT,winReward} from '../site/kids-core.mjs';
import {notebookEvidence} from '../site/kids-coach.mjs';
const p=[1,0,0,1,3,2,0,0,0,0,0,3];
const actions=moves(p).map(m=>({...m,value:[4,5].includes(m.hole)?1:0,reason:'勝敗表',tableVerified:true}));
test('notebook only accepts legal table-backed losing move and table-backed winning alternative',()=>{
 assert.deepEqual(notebookEvidence(p,actions,0),{hole:0,wins:[4,5]});
 assert.equal(notebookEvidence(p,actions,4),null);
 assert.equal(notebookEvidence(p,actions,2),null);
 for(const reason of ['確認済み開始局面の解析記録','ルールで確定','表を読めません','推定',undefined]){
  assert.equal(notebookEvidence(p,actions.map(a=>a.hole===0?{...a,reason,tableVerified:false}:a),0),null);
  assert.equal(notebookEvidence(p,actions.map(a=>a.value===1?{...a,reason,tableVerified:false}:a),0),null);
 }
 assert.equal(notebookEvidence(p,actions.map(a=>a.hole===0?{...a,value:null}:a),0),null);
 assert.deepEqual(notebookEvidence(p,actions.map(a=>({...a,reason:'勝敗表／同梱表で確定'})),0),{hole:0,wins:[4,5]});
});
test('note cap, deduplication, deletion, migration and corrupt storage',()=>{
 const data=new Map([['mancala-kids-r3',JSON.stringify({wins:[3,0,0,0],sideWins:[2,1]})]]);const storage={getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v)};const q=loadProgress(storage);
 assert.deepEqual(q.notes,[]);assert.equal(q.layout,'side');assert.equal(starCount(q),3);
 assert.equal(rememberMistake(q,p,null),false);const proof=notebookEvidence(p,actions,0);assert.equal(rememberMistake(q,p,proof),true);assert.equal(rememberMistake(q,p,proof),false);
 // Distinct legal board records exercise storage retention independently of proof generation.
 for(let i=1;i<=20;i++)rememberMistake(q,[i,1,0,0,0,0,1,0,0,0,0,0],{hole:0,wins:[1]});
 assert.equal(q.notes.length,NOTE_LIMIT);assert.equal(q.notes[0].board[0],20);assert.equal(q.notes.at(-1).board[0],9);
 forgetMistake(q,q.notes[0].board);assert.equal(q.notes.length,NOTE_LIMIT-1);
 q.layout='side';saveProgress(storage,q);assert.deepEqual(loadProgress(storage),q);
 assert.deepEqual(loadProgress({getItem:()=>JSON.stringify({notes:[{}, {board:[1],hole:0}, {board:p,hole:2}]})}).notes,[]);
});
test('challenge stats isolated from normal wins, migrated and persisted',()=>{
 const q=loadProgress(null);recordChallenge(q,0,true,0,1);recordChallenge(q,1,false,0,1);recordChallenge(q,1,true,1,2);
 assert.deepEqual(q.challengeGames,[1,2]);assert.deepEqual(q.challengeWins,[1,1]);assert.deepEqual(q.sideWins,[0,0]);assert.equal(starCount(q),winReward(0,1,true)+winReward(1,2,true));
 recordWin(q,0,1,1);assert.deepEqual(q.challengeGames,[1,2]);assert.deepEqual(q.sideWins,[0,1]);assert.equal(starCount(q),winReward(0,1,true)+winReward(1,2,true)+winReward(0,1));
});
test('counting question matches the real path for both players, both goals and wrap',()=>{
 let checked=0;for(let h=0;h<6;h++)for(let n=1;n<=46;n++)for(let t=0;t<2;t++){
  const b=Array(12).fill(0);b[h]=n;b[(h+1)%6]=1;b[6]=1;
  const expected=(h+n+7*t)%14;assert.equal(lastLanding(b,t,h),expected);assert.equal(lastLanding(b,t,h),planMove(b,t,[0,0],h).frames.at(-1).to);checked++;
 }assert.equal(checked,552);
});
