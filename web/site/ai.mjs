import {moves,terminal,sum,actionValue} from './model.mjs';
export function heuristic(p){const dist=x=>x.reduce((a,v,i)=>a+(6-i)*v,0);return dist(p.slice(6))-dist(p.slice(0,6)) + .3*(sum(p.slice(6))-sum(p.slice(0,6)))}
function search(p,depth){const t=terminal(p);if(t!==null)return t?10000+depth:-10000-depth;if(depth===0)return heuristic(p);return Math.max(...moves(p).map(m=>search(m.board,depth-1)*(m.same?1:-1)))}
const pick=(xs,rng)=>xs[Math.floor(rng()*xs.length)];
export function shallow(p,depth=4){const ms=moves(p);return ms.sort((a,b)=>search(b.board,depth-1)*(b.same?1:-1)-search(a.board,depth-1)*(a.same?1:-1)||a.hole-b.hole)[0]}
export const ADVANCED_DEPTH=8, ADVANCED_NODES=8000;
export function advancedSearch(p){
 const legal=moves(p);if(!legal.length)return {move:null,depth:0,nodes:0};
 let nodes=0, best=null, depth=0;
 const stop=Symbol('adult search budget');
 // Order only by rule-derived information; no table access. Same-turn moves
 // retain the score and window, whereas a pass reverses both.
 const order=ms=>ms.map(m=>({m,score:(m.same?1:-1)*(terminal(m.board)===null?heuristic(m.board):terminal(m.board)?10000:-10000)})).sort((a,b)=>b.score-a.score||a.m.hole-b.m.hole).map(x=>x.m);
 function score(q,remaining,alpha,beta,ply){
  if(nodes>=ADVANCED_NODES)throw stop;nodes++;
  const t=terminal(q);if(t!==null)return t?10000-ply:-10000+ply;
  if(!remaining)return heuristic(q);
  let value=-Infinity;
  for(const m of order(moves(q))){
   const v=m.same?score(m.board,remaining-1,alpha,beta,ply+1):-score(m.board,remaining-1,-beta,-alpha,ply+1);
   value=Math.max(value,v);alpha=Math.max(alpha,v);if(alpha>=beta)break;
  }
  return value;
 }
 // A completed root iteration is published atomically. Never use a partial
 // comparison of root choices. Root order is stable (ties choose smaller hole).
 for(let d=5;d<=ADVANCED_DEPTH;d++){
  try{
   let candidate=null,value=-Infinity;
   for(const m of legal){
    const v=m.same?score(m.board,d-1,value,Infinity,1):-score(m.board,d-1,-Infinity,-value,1);
    if(candidate===null||v>value){value=v;candidate=m}
   }
   best=candidate;depth=d;
   if(Math.abs(value)>9000)break; // a forced terminal result within the horizon
  }catch(e){if(e!==stop)throw e;break}
 }
 return {move:best??shallow(p),depth:depth||4,nodes};
}

export function advancedFallback(p,reason=''){return {move:advancedSearch(p).move,exact:false,note:'勝敗表を参照できないため上級の読みで代行（完全ではありません）'+reason}}
async function trap(m,table){if(m.same||terminal(m.board)!==null)return null;let replies;try{replies=await table.actions(m.board)}catch{return null}if(!replies.length||replies.some(x=>x.value===null))return null;return replies.filter(x=>x.value===0).length/replies.length}
async function selectMove(p,level,table,rng=Math.random){const ms=moves(p);if(!ms.length)return {move:null,exact:true,note:'終局'};if(level===0)return {move:pick(ms,rng),exact:false,note:'入門：ランダム'};if(level===1){const immediate=ms.filter(m=>actionValue(terminal(m.board),m.same)===1),bonus=ms.filter(m=>m.same);return {move:pick(immediate.length?immediate:bonus.length?bonus:ms,rng),exact:false,note:'初級：即勝・連続着手を優先'}}if(level===2)return {move:shallow(p),exact:false,note:'中級：4着手読み（推定）'};let a;try{a=await table.actions(p)}catch(e){return advancedFallback(p)}if(!Array.isArray(a))return advancedFallback(p);const win=a.filter(m=>m.value===1);if(win.length)return {move:win.find(m=>actionValue(terminal(m.board),m.same)===1)||win[0],exact:true,note:'表で勝ちと確定した手'};if(a.length!==ms.length||a.some(m=>m.value!==0&&m.value!==1))return advancedFallback(p,a.find(m=>m.reason?.includes('表の置き場が混んでいます'))?.reason||'');if(level===3){const scores=await Promise.all(a.map(m=>trap(m,table)));const best=Math.max(...scores.map(x=>x??-1));if(best>=0)return {move:a[scores.indexOf(best)],exact:true,note:'確定負け：相手の負け手の割合が大きい手（交代直後の比較）'}}return {move:a[0],exact:true,note:'全着手が負けと確定'} }

// Prepare the chosen continuation while the UI animates and the human thinks.
// Selection, RNG use, tie order and exact/fallback wording stay in selectMove.
export async function chooseMove(p,level,table,rng=Math.random){
  const result=await selectMove(p,level,table,rng);
  if(level>=3&&result.move&&table.autoPrefetch)table.schedulePrepare?.(result.move.board);
  return result;
}
