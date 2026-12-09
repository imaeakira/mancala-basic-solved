import assert from 'node:assert/strict';
import {test} from 'node:test';
import {moves,moveKind,terminal} from '../site/model.mjs';
import {gentleMove,kidChoose,ruleRecap,reviewEvidence} from '../site/kids-coach.mjs';
import {planMove,fixedRing} from '../site/kids-core.mjs';
let seed=0x5a2121;
const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
const noTable={actions:async()=>{throw Error('table must not be used by Mame')}};
test('beginner policy always selects an actual legal sow; no table dependency or exact claim',async()=>{
 for(let n=1;n<=4;n++)for(let game=0;game<20;game++){
  let p=Array(12).fill(n),turn=0,steps=0;
  while(terminal(p)===null){const ms=moves(p),chosen=await kidChoose(p,0,noTable,rng);assert.equal(chosen.exact,false);assert.deepEqual(chosen.move,ms.find(m=>m.hole===chosen.move.hole));p=chosen.move.board;if(!chosen.move.same)turn=1-turn;assert.ok(++steps<1000);}
  assert.ok([0,1].includes(terminal(p)));
 }
 assert.equal(gentleMove([0,0,0,0,0,0,1,0,0,0,0,0]),null);
});
test('random branch keeps legacy seeded paths, not a forced loss or win',()=>{const p=Array(12).fill(2);assert.deepEqual(gentleMove(p,()=>0),moves(p)[0]);});
test('recap uses concrete rule and never calls a heuristic winning; end precedes bonus',()=>{
 const end=[0,0,0,0,0,1,1,0,0,0,0,0];assert.match(ruleRecap({board:end,hole:5}),/0こに なると かち/);assert.doesNotMatch(ruleRecap({board:end,hole:5}),/もういっかい/);
 const again=[1,0,0,0,2,0,1,0,0,0,0,0];assert.match(ruleRecap({board:again,hole:4}),/ゴールに ぴったりで もういっかい/);
 assert.match(ruleRecap({board:Array(12).fill(2),hole:0}),/1ばんの たまは 2こ.*6つ/);
 assert.match(ruleRecap(null),/かず/);
 const ms=moves(Array(12).fill(2));assert.equal(reviewEvidence(ms.map(m=>({...m,value:null})),0),null);
});
test('instant completion uses last frame with exact board, both orientations and long sow',()=>{for(const p of [[13,0,0,0,1,0,1,0,0,0,0,0],[28,0,0,0,1,0,1,0,0,0,0,0]])for(const turn of [0,1]){const plan=planMove(p,turn,[0,0],0);assert.deepEqual(plan.frames.at(-1).ring,fixedRing(plan.board,plan.turn,plan.goals));assert.equal(plan.frames.length,p[0]);}});
