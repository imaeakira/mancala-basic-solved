import assert from 'node:assert/strict';
import {test} from 'node:test';
import {INITIAL,moves,sow,terminal,sum} from '../site/model.mjs';
import {adultFreeAdvance,adultSowFrames,adultTreePosition} from '../site/app.mjs';
const start=()=>({board:[...INITIAL],goals:[0,0]});
const total=p=>sum(p.board)+sum(p.goals);

test('free board retains goals across extra move and turn exchange, without altering history',()=>{
 const root=start(), a=adultFreeAdvance(root,sow(root.board,2));
 assert.deepEqual(a.goals,[1,0]);assert.equal(sum(a.board),47);
 const b=adultFreeAdvance(a,sow(a.board,5));
 assert.deepEqual(b.goals,[0,2]);assert.equal(sum(b.board),46);
 assert.equal(total(b),48);assert.deepEqual(root,start());assert.deepEqual(a.goals,[1,0]);
});

test('both goals, terminal and repeated turns agree with physical replay and animation',()=>{
 let seed=123456789,checked=0,both=0,ends=0;
 const random=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n};
 for(let k=0;k<200;k++){
  let pos=start(),path=[];
  while(terminal(pos.board)===null&&path.length<180){
   const legal=moves(pos.board),m=legal[random(legal.length)],snapshot=JSON.stringify(pos);
   path.push(m.hole+1);
   const next=adultFreeAdvance(pos,m),frames=adultSowFrames(pos.board,pos.goals,0,m);
   const last=frames.drops.at(-1).ring,physicalGoals=[last[6],last[13]];
   assert.deepEqual(next.goals,m.same?physicalGoals:physicalGoals.reverse());
   const fixed=adultTreePosition(INITIAL,path);
   assert.deepEqual(next.board,fixed.board);assert.deepEqual(next.goals,[fixed.goals[fixed.turn],fixed.goals[1-fixed.turn]]);
   assert.equal(total(next),48);assert.equal(JSON.stringify(pos),snapshot);
   if(next.goals.every(Boolean))both++;
   if(terminal(next.board)!==null)ends++;
   checked++;pos=next;
  }
 }
 assert(checked>1000&&both>1000&&ends>0,{checked,both,ends});
 console.log(`free board replay: ${checked} moves; ${both} with both goals occupied; ${ends} terminal moves`);
});
