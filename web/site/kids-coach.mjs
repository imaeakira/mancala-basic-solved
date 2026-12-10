// Child UI only. Exact claims use the table, the terminal rule, or the documented opening facts.
import {moves,moveKind,terminal,sum,sow} from './model.mjs';
import {chooseMove,shallow} from './ai.mjs';
import {boardNumber,holeNumber} from './kids-core.mjs';
export const OPENING_FACTS=Object.freeze({1:1,2:1,3:0,4:1});
export const OPENING_TWO_VALUES=Object.freeze([0,0,0,0,0,1]); // 0-based holes; supplied full-table observation
export const knownValue=v=>v===0||v===1;
export async function openingSide(n,table){
 const board=Array(12).fill(n),supplied=OPENING_FACTS[n];
 let r;try{r=await table.lookup(board)}catch{}
 if(knownValue(r?.value)){
  if(knownValue(supplied)&&supplied!==r.value)return {turn:null,reason:'conflict'};
  return {turn:r.value===1?0:1,reason:'table'};
 }
 if(knownValue(supplied))return {turn:supplied===1?0:1,reason:'documented'};
 return {turn:null,reason:'unknown'};
}
// The six entries below are an embedded excerpt of the already-checked full table,
// not a heuristic. If a readable table disagrees, expose no opening advice.
export async function kidActions(board,table){
 let raw=[];try{raw=await table.actions(board,{tableEvidence:true})}catch{}
 if(!board.every(x=>x===2))return raw;
 const ms=moves(board);let root;try{root=await table.lookup(board)}catch{}
 if(root?.value===0||raw.some(x=>knownValue(x.value)&&OPENING_TWO_VALUES[x.hole]!==x.value))return ms.map(m=>({...m,value:null,reason:'開始局面の解析記録と表が不一致'}));
 return ms.map(m=>{const r=raw.find(x=>x.hole===m.hole);return knownValue(r?.value)?r:{...m,value:OPENING_TWO_VALUES[m.hole],reason:'確認済み開始局面の解析記録'}});
}
export async function openingTwoProof(table){
 const board=Array(12).fill(2),a=await kidActions(board,table);
 if(a.length!==6||a.some(x=>!knownValue(x.value)))return null;
 return {board,wins:a.filter(x=>x.value===1).map(x=>x.hole)};
}
// The beginner character sometimes helps the learner. This is a play policy,
// never a claim about a solved position. No table or network is required.
// Predict with a few bounded, local playouts of ordinary legal moves.
// They are NOT solved-table evidence, and are never used in a hint.
function learnerRollout(m,bonus,rng){
 let board=m.board,turn=m.same?0:1,t;
 while((t=terminal(board))===null){const holes=[],again=[];
  // Both goals are at 6 mod 7. If a move can end the game, there
  // is only one legal hole; the pool choice is then immaterial.
  for(let h=0;h<6;h++)if(board[h]){holes.push(h);if((h+board[h])%7===6)again.push(h)}
  const pool=turn===1&&bonus&&again.length?again:holes;
  const a=sow(board,pool[Math.floor(rng()*pool.length)]);board=a.board;if(!a.same)turn=1-turn;
 }
 return (t===1?turn:1-turn)===1?1:0;
}
export function gentleMove(p,rng=Math.random){
 const ms=moves(p);if(!ms.length)return null;
 if(ms.length===1||rng()<.15)return ms[Math.floor(rng()*ms.length)];
 // Favor hands that make winning more likely even for a beginner who loves
 // bonus turns. Avoid a terminal win whenever another legal move exists.
 const choices=ms.filter(m=>moveKind(m)!=='end');if(!choices.length)return ms[0];
 return choices.map(m=>({m,score:Array.from({length:8},(_,i)=>learnerRollout(m,i%2===0,rng)).reduce((a,b)=>a+b,0)}))
  .sort((a,b)=>b.score-a.score||Number(a.m.same)-Number(b.m.same)||a.m.hole-b.m.hole)[0].m;
}
// A review may only say "winning" with exact evidence; otherwise teach a
// concrete rule using the actual last move by this player, or the count rule.
export function ruleRecap(entry){
 if(!entry)return 'ゴールまで いくつ？ たまの かずと くらべてみよう。';
 const m=moves(entry.board).find(x=>x.hole===entry.hole);
 if(!m)return 'ゴールまで いくつ？ たまの かずと くらべてみよう。';
 if(moveKind(m)==='end')return 'じぶんの あなが ぜんぶ 0こに なると かち！ ゴールの かずは かんけいないよ。';
 if(moveKind(m)==='again')return `${holeNumber(entry.hole,entry.turn)}ばんから ${entry.board[entry.hole]}こ。 ゴールに ぴったりで もういっかい！`;
 return `${holeNumber(entry.hole,entry.turn)}ばんの たまは ${entry.board[entry.hole]}こ。 ${holeNumber(6,entry.turn)}ばんの ゴールまでは ${6-entry.hole}つ。 つぎは かぞえてみよう！`;
}
export async function kidChoose(p,level,table,rng=Math.random,analysis=null){
 if(level===0)return {move:gentleMove(p,rng),exact:false};
 if(level===1){ // A friend who likes extra turns, but does not make that the only rule.
  if(rng()<.10)return chooseMove(p,1,table,rng);
  return {move:shallow(p,2),exact:false};
 }
 if(level===2)return {move:shallow(p,3),exact:false};
 if(level===4){
  // Only an exact legal win or a complete set of losing moves is certified.
  const a=await (analysis??kidActions(p,table)),outcome=positionOutcome(p,a);
  if(outcome===1)return {move:a.find(m=>m.value===1&&moveKind(m)==='end')||a.find(m=>m.value===1),exact:true};
  if(outcome===0&&moves(p).length){
   // 12/9（1こずつの対局で、せんせい が まめ より弱く見えた問題）：負けと決まった盤でも、ヒントの むらさき と同じ数え方で ねばる
   // （すぐ あいての ばんに なる 手の 中で、あいての かてる 手が いちばん 少ない 手）。数えられない時は前と同じ いちばん左の手。
   const advice=await hintAdvice(a,table),pool=advice.kind==='resist'?moves(p).filter(m=>advice.holes.includes(m.hole)):[];
   return {move:pool.length?pool[Math.floor(rng()*pool.length)]:moves(p)[0],exact:true};
  }
  return {move:shallow(p,5),exact:false};
 }
 return chooseMove(p,level,table,rng);
}
// Losing position only: compare ALL immediately handed-over positions with complete reply values.
// A continuing turn is not an opponent reply; do not pretend to have compared it.
export async function hintAdvice(actions,table){
 const wins=actions.filter(x=>x.value===1).map(x=>x.hole);
 if(wins.length)return {kind:'win',holes:wins};
 if(!actions.length||actions.some(x=>x.value!==0))return {kind:'unknown',holes:[]};
 const candidates=actions.filter(x=>moveKind(x)==='pass');
 if(!candidates.length)return {kind:'loss',holes:[]};
 const scores=await Promise.all(candidates.map(async m=>{
  try{const reply=await table.actions(m.board);if(!reply.length||reply.some(x=>!knownValue(x.value)))return null;return {hole:m.hole,count:reply.filter(x=>x.value===1).length}}catch{return null}
 }));
 if(scores.some(x=>x===null))return {kind:'loss',holes:[]};
 const min=Math.min(...scores.map(x=>x.count));
 return {kind:'resist',holes:scores.filter(x=>x.count===min).map(x=>x.hole),count:min};
}
export function reviewEvidence(actions,hole){
 const chosen=actions.find(x=>x.hole===hole);
 if(chosen?.value!==0)return null;
 const wins=actions.filter(x=>x.value===1).map(x=>x.hole);
 return wins.length?{hole,wins}:null;
}
export const dayKey=(d=new Date())=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
export function dailyIndex(key,length){let h=0;for(const c of key)h=(Math.imul(h,31)+c.charCodeAt(0))>>>0;return h%length}
// R13: all questions use table-certified examples generated from 48-stone analysis.
export const TIPS=Object.freeze([
 {id:'start4',title:'3ばんから はじめよう',summary:'4こずつなら 3ばん。 つぎは 5ばんか 6ばん！',question:'はじめの かてる ては どこ？'},
 {id:'reply4',title:'はじめの チャンス',summary:'あいての はじめの てを みよう。 いい てを のがしたら チャンス！',question:'あいての はじめの ての あと。 かてる ては？'},
 {id:'trap',title:'もういっかいに だまされない',summary:'もういっかい できても、かてる てとは かぎらないよ。',question:'もういっかい より かてる てを さがそう！'},
 {id:'guard',title:'あいての あとすこしを みよう',summary:'あいてが つぎの ばんで 0こに できる ては さけよう。',question:'あいてを すぐに かたせない ては？'},
 {id:'goals',title:'ゴールの かずだけで きめない',summary:'ゴールに たくさん いれる てでも、まける ことが あるよ。',question:'ゴールの かずより かてる てを さがそう！'}
]);
export function tipQuestion(data,id,index){const q=data?.version===1&&data.initial===4?data.cards?.[id]?.[index]:null;if(!q||!Array.isArray(q.board)||q.board.length!==12||!Array.isArray(q.wins)||!q.wins.length)return null;const legal=moves(q.board).map(m=>m.hole);return q.wins.every(h=>legal.includes(h))&&new Set(q.wins).size===q.wins.length?q:null}
export function stonesLeft(board,turn,side=0){const start=turn===side?0:6;return sum(board.slice(start,start+6))}

// Future researched positions can be added as kind:"table" with a board and short wording.
// Only complete evidence with a nonempty winning set permits a "winning move" exercise.
export async function verifiedTipHoles(board,table){const a=await kidActions(board,table);return a.length&&a.every(x=>knownValue(x.value))?a.filter(x=>x.value===1).map(x=>x.hole):[]}

// R5: choice and evidence are independent. No lookup may block starting a game.
export function chooseStartSide(choice,rng=Math.random){return choice==='second'?1:choice==='random'?(rng()<.5?0:1):0}
export function openingMessage(side,turn,teacher=false){
 if(side?.turn!==0&&side?.turn!==1)return 'はじめの かちまけは まだ わからないよ。';
 if(side.turn===turn)return 'いい てを つづけると かてる ばんだよ。';
 return teacher?'せんせいは まけない ならびだよ。 ねばる れんしゅう！':'あいてが まちがえなければ かてない ばん。 チャンスを まとう！';
}
// One verified winning action proves a win; a loss requires every legal action.
export function positionOutcome(board,actions){
 const t=terminal(board);if(t!==null)return t;
 const legal=moves(board),values=legal.map(m=>actions.find(a=>a.hole===m.hole)?.value);
 return values.includes(1)?1:values.length&&values.every(v=>v===0)?0:null;
}
export function chanceHoles(before,board,actions){
 if(before!==1||positionOutcome(board,actions)!==1)return [];
 return moves(board).filter(m=>actions.some(a=>a.hole===m.hole&&a.value===1)).map(m=>m.hole);
}
// Use the physical source and final destination of the very same animated move.
export function moveComment(name,entry,plan){
 const count=entry.board[entry.hole],last=plan.frames.at(-1).to;
 return `${name}は ${boardNumber(plan.source)}ばんから ${count}こ。 さいごは ${boardNumber(last)}ばん${last===6||last===13?'の ゴール':''}！`;
}

// Notebook evidence is stricter than the ordinary review: no embedded opening
// excerpt, heuristic, unknown value or rule-only result qualifies as a table read.
export function notebookEvidence(board,actions,hole){
 const legal=new Set(moves(board).map(m=>m.hole));
 const exact=actions.filter(a=>legal.has(a.hole)&&a.tableVerified===true);
 return reviewEvidence(exact,hole);
}

// A demonstration is a winning line, not a heuristic analysis. When the
// opponent is losing, *all* legal actions must be certified losses before
// choosing one; no distance-to-win ranking exists in the binary table.
export function reviewContinuation(board,turn,actions){
 const legal=moves(board);
 if(!legal.length||positionOutcome(board,actions)!==(turn===0?1:0))return null;
 const certified=legal.filter(m=>actions.some(a=>a.hole===m.hole&&a.value===(turn===0?1:0)));
 if(turn===1&&certified.length!==legal.length)return null;
 return (turn===0?certified.find(m=>moveKind(m)==='end'):null)||certified[0]||null;
}

// R9: only the supplied, validated opening tree. No inference at the depth limit.
// TSV and JSON use holes/seats 1..6 / 1..2; the game uses 0-based values.
export function openingLessonNode(data,path,learner){
 const node=data?.nodes?.[path];if(!node)return null;
 const turn=node.seat===learner?0:1;
 return {board:node.board,turn,win:node.win,wins:node.wins.map(h=>h-1),learnerWin:turn===0?node.win===1:node.win===0,boundary:path.length>=data.depth||terminal(node.board)!==null};
}
export function openingLessonNext(data,path,hole,learner){
 const a=openingLessonNode(data,path,learner);if(!a||a.boundary)return null;
 const m=moves(a.board).find(x=>x.hole===hole);if(!m)return null;
 const next=path+String(hole+1),b=openingLessonNode(data,next,learner);
 if(!b||b.turn!==(m.same?a.turn:1-a.turn)||b.board.join(',')!==m.board.join(',')||Number(m.same?b.win:1-b.win)!==Number(a.wins.includes(hole)))return null;
 return {path:next,node:b};
}
// Exact, finite one-turn certificates (not a heuristic or a replacement table).
export function finishInTurn(board){
 return moves(board).some(m=>moveKind(m)==='end'||m.same&&finishInTurn(m.board));
}
export function exactRuleCue(board,hole){
 const m=moves(board).find(x=>x.hole===hole);if(!m)return '';
 if(moveKind(m)==='end'||m.same&&finishInTurn(m.board))return 'この ばんで ぜんぶ なくせる てだよ！';
 if(!m.same&&finishInTurn(m.board))return 'あいてが つぎの ばんで ぜんぶ なくせる てだったよ。';
 return '';
}

// R16: the opponent in a failed-tip demonstration never uses shallow search.
// Prefer a verified edge in the existing five-move opening tree. Beyond its
// boundary, ask the actual table (including its bundled fallback/terminal rule).
export async function tipCertifiedReply(board,table,opening=null,path=null,learner=null){
 const legal=moves(board);if(!legal.length)return null;
 if(opening&&typeof path==='string'&&(learner===1||learner===2)){
  const a=openingLessonNode(opening,path,learner);
  if(a&&a.turn===1&&!a.boundary&&a.board.join(',')===board.join(',')){
   // A contradiction must stop the demonstration, not silently switch policies.
   if(a.win!==1)return null;
   const choices=legal.filter(m=>a.wins.includes(m.hole)&&openingLessonNext(opening,path,m.hole,learner));
   return choices.find(m=>moveKind(m)==='end')||choices[0]||null;
  }
 }
 let actions;try{actions=await table.actions(board)}catch{return null}
 const certified=legal.filter(m=>actions.some(a=>a.hole===m.hole&&a.value===1));
 return certified.find(m=>moveKind(m)==='end')||certified[0]||null;
}

// The warning is conditional on perfect play, even when the teacher must use a substitute.
export function teacherWarning(side,choice,available=true){
 if(side?.turn!==0&&side?.turn!==1)return '';
 const good=side.turn===0?'じぶんから':'あいてから',bad=side.turn===0?'あいてから':'じぶんから';
 if(choice!=='random'&&(choice==='second'?1:0)===side.turn)return '';
 const state=choice==='random'?`じゃんけんで ${bad}に なったら、せんせいは まけない ならびだよ。`:'この ならびでは、せんせいは まけないよ。';
 const fallback='いまは こたえを よめないので、せんせいも まちがえる ことが あるよ。';
 return `${available?state:(choice==='random'?`じゃんけんで ${bad}は、せんせいが まけない ならび。 `:'せんせいが まけない ならび。 ')+fallback} ${good}なら かてる みちが あるよ。`;
}
// Rule-only advice is deliberately separate from green solved-table marks.
export function ruleHint(board){
 const legal=moves(board),finish=[],bonus=[],unsafe=[];
 for(const m of legal){const cue=exactRuleCue(board,m.hole);
  if(cue.startsWith('この'))finish.push(m.hole);
  else if(cue.startsWith('あいて'))unsafe.push(m.hole);
  else if(moveKind(m)==='again')bonus.push(m.hole);
 }
 if(finish.length)return {kind:'rule',holes:finish,text:'あおく ひかる てから、この ばんで ぜんぶ なくせるよ。'};
 if(bonus.length)return {kind:'rule',holes:bonus,text:'あおく ひかる ては もういっかい できるよ。 いつも かてる わけでは ないよ。'+(unsafe.length?' あいてが つぎの ばんで 0こに できる ては さけよう。':'')};
 if(unsafe.length)return {kind:'rule',holes:unsafe,text:'あおく ひかる ては さけよう。 あいてが つぎの ばんで ぜんぶ なくせるよ。'};
 return {kind:'rule',holes:[],text:'ゴールまで いくつ？ たまの かずと くらべて、あいての たまも みよう。'};
}
