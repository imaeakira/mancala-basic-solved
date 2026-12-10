import assert from 'node:assert/strict';
import {test} from 'node:test';
import {adultAdvancedSearch,adultChooseOpponent,ADULT_ADVANCED_NODES,adultRandomStart} from '../site/app.mjs';
import {chooseMove,heuristic} from '../site/ai.mjs';
import {INITIAL,moves,terminal,actionValue} from '../site/model.mjs';
const rngOf=seed=>()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
const noTable=new Proxy({}, {get(){throw Error('AI must not access the table')}});
// Independent exhaustive minimax at the exact completed depth. Both turns and
// terminal positions count as plies. The early exit does not change the result.
function reference(p,depth){
 function score(q,d,ply){const t=terminal(q);if(t!==null)return t?10000-ply:-10000+ply;if(!d)return heuristic(q);return Math.max(...moves(q).map(m=>(m.same?1:-1)*score(m.board,d-1,ply+1)))}
 return moves(p).map(m=>[m.hole,(m.same?1:-1)*score(m.board,depth-1,1)]).sort((a,b)=>b[1]-a[1]||a[0]-b[0])[0][0];
}
test('advanced bounded search matches full minimax at its completed depth, without table or prefetch',async()=>{
 const positions=[INITIAL,...Array.from({length:30},(_,i)=>adultRandomStart({min:12,max:20,rng:rngOf(i+6)}).board)];
 for(const p of positions){const a=adultAdvancedSearch(p);assert.ok(a.depth>=5&&a.depth<=8,a.depth);assert.ok(a.nodes<=ADULT_ADVANCED_NODES);assert.equal(a.move.hole,reference(p,a.depth));assert.equal((await adultChooseOpponent(p,3,noTable)).move.hole,a.move.hole)}
});
test('levels 0–2 and practice keep the original selection, including losing positions',async()=>{
 const p=INITIAL,reader={actions:async q=>moves(q).map(m=>({...m,value:0}))};
 for(let level=0;level<=2;level++)assert.deepEqual(await adultChooseOpponent(p,level,noTable,rngOf(42)),await chooseMove(p,level,noTable,rngOf(42)));
 assert.deepEqual(await adultChooseOpponent(p,4,reader,rngOf(42),true),await chooseMove(p,4,reader,rngOf(42)));
});
// An exact independent solver for small positions. No solver for the full table
// is needed to check the policy for confirmed wins and reply ratios.
const cache=new Map();
function value(p){const t=terminal(p);if(t!==null)return t;const key=p.join(',');if(!cache.has(key))cache.set(key,Number(moves(p).some(m=>actionValue(value(m.board),m.same)===1)));return cache.get(key)}
function exactActions(p){return moves(p).map(m=>({...m,value:actionValue(value(m.board),m.same)}))}
test('master: confirmed win, including immediate win priority; on losses maximize verified opponent losing-reply ratio',async()=>{
 let wins=0,losses=0,comparable=0,nonFirst=0;const reader={actions:async p=>exactActions(p)};
 for(let seed=1;seed<=150;seed++){
  const p=adultRandomStart({min:5,max:10,rng:rngOf(seed)}).board,a=exactActions(p),r=await adultChooseOpponent(p,4,reader);assert.equal(r.exact,true);
  const win=a.filter(m=>m.value===1);
  if(win.length){wins++;assert.equal(a.find(m=>m.hole===r.move.hole).value,1);const immediate=win.find(m=>actionValue(terminal(m.board),m.same)===1);if(immediate)assert.equal(r.move.hole,immediate.hole)}
  else{losses++;const scores=a.map(m=>{if(m.same||terminal(m.board)!==null)return -1;const replies=exactActions(m.board);return replies.filter(x=>x.value===0).length/replies.length});const best=Math.max(...scores);if(best>=0)comparable++;const expected=a[best>=0?scores.indexOf(best):0].hole;if(expected!==a[0].hole)nonFirst++;assert.equal(r.move.hole,expected)}
 }
 assert.ok(wins&&losses&&comparable&&nonFirst);console.log({wins,losses,comparable,nonFirst});
});
