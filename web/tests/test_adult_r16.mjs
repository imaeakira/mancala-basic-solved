import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {adultRandomStart,ADULT_RANDOM_MIN,adultOpponentLevels,adultChooseOpponent,adultOpeningChoices,researchPosition} from '../site/app.mjs';
import {INITIAL,moves,replay,sum,terminal,actionValue} from '../site/model.mjs';
import {chooseMove} from '../site/ai.mjs';
import {FALLBACK_MAX} from '../site/config.mjs';
const rngOf=seed=>()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
const unreachableTable={actions(){throw Error('this level must not read the table')}};
const data=JSON.parse(await readFile(new URL('../site/content/research.json',import.meta.url),'utf8'));

test('random intermediate starts: 800 legal witnesses, both local table caps, no consecutive repeat',()=>{
 for(const max of [FALLBACK_MAX,31]){
  let previous=null;const unique=new Set();
  for(let seed=1;seed<=200;seed++){
   // Same seed twice exercises the exclusion of the previous result, not just chance.
   for(let i=0;i<2;i++){
    const r=adultRandomStart({max,previous,rng:rngOf(seed)});
    assert.ok(sum(r.board)>=ADULT_RANDOM_MIN&&sum(r.board)<=max);
    assert.equal(terminal(r.board),null);assert.notDeepEqual(r.board,previous);
    assert.deepEqual(replay(INITIAL,0,r.path).board,r.board);
    unique.add(r.board.join(','));previous=r.board;
   }
  }
  assert.ok(unique.size>100);
 }
});

test('opponent labels and guide agree with actual random / bonus / immediate win / 4-ply selection',async()=>{
 const desc=adultOpponentLevels;
 assert.deepEqual(desc.map(x=>x.label),['入門：ランダム','初級：連続手優先','中級：4手先を読む','上級：8手先を読む','達人：最善手＋ミス誘導']);  // 12/11：ドロップダウンは「上級：8手先を読む」（最大は付けない）
 assert.match(desc[0].detail,/同じ確率/);assert.match(desc[1].detail,/1手で勝てる手を優先.*連続手を優先.*ランダム/);assert.match(desc[2].detail,/4手先.*確定ではありません/);
 const p=[6,5,4,0,0,0,1,1,1,1,1,1],legal=moves(p);
 for(let i=0;i<legal.length;i++)assert.equal((await adultChooseOpponent(p,0,unreachableTable,()=> (i+.5)/legal.length)).move.hole,legal[i].hole);
 const bonus=moves(INITIAL).filter(m=>m.same);assert.equal(bonus.length,1);
 assert.equal((await adultChooseOpponent(INITIAL,1,unreachableTable,()=>.99)).move.hole,bonus[0].hole);
 for(let i=0;i<legal.length;i++)assert.equal((await adultChooseOpponent(p,1,unreachableTable,()=> (i+.5)/legal.length)).move.hole,legal[i].hole);
 const noBonus=[1,1,1,0,0,0,1,1,1,1,1,1];assert.ok(moves(noBonus).every(m=>!m.same));
 assert.equal((await adultChooseOpponent(noBonus,1,unreachableTable,()=>.99)).move.hole,2);
 const instant=[0,0,0,0,0,1,1,0,0,0,0,0];assert.equal(actionValue(terminal((await adultChooseOpponent(instant,1,unreachableTable)).move.board),true),1);
 // Independent four-ply score based on the described distance, counts and terminal priorities.
 const dist=pits=>pits.reduce((v,k,i)=>v+(6-i)*k,0);
 function score(q,depth){const t=terminal(q);if(t!==null)return t?10000+depth:-10000-depth;if(!depth)return dist(q.slice(6))-dist(q.slice(0,6))+.3*(sum(q.slice(6))-sum(q.slice(0,6)));return Math.max(...moves(q).map(m=>(m.same?1:-1)*score(m.board,depth-1)));}
 for(const q of [INITIAL,p,noBonus,instant]){
  const values=moves(q).map(m=>[m.hole,(m.same?1:-1)*score(m.board,3)]),expected=values.sort((a,b)=>b[1]-a[1]||a[0]-b[0])[0][0];
  assert.equal((await adultChooseOpponent(q,2,unreachableTable)).move.hole,expected);
 }
});

test('adult level guide: advanced never uses the table; master uses confirmed wins and traps',async()=>{
 const p=INITIAL.slice(),root=moves(p),key=q=>q.join(','),rootKey=key(p),target=root.find(m=>m.hole===5);
 const table={async actions(q){if(key(q)===rootKey)return root.map(m=>({...m,value:0}));const r=moves(q);return r.map((m,i)=>({...m,value:key(q)===key(target.board)&&i>0?0:1}));}};
 assert.match(adultOpponentLevels[3].detail,/最大8手先/);assert.doesNotMatch(adultOpponentLevels[3].detail,/勝敗表は使いません/);
 assert.match(adultOpponentLevels[4].detail,/相手の負け手の割合が最も高い手/);
 assert.equal((await adultChooseOpponent(p,3,unreachableTable)).exact,false);
 assert.equal((await adultChooseOpponent(p,4,table)).move.hole,5);
 const known={async actions(){return root.map(m=>({...m,value:m.hole===1||m.hole===5?1:null}))}};
 const unknown={async actions(){return root.map(m=>({...m,value:null}))}};
 assert.equal((await adultChooseOpponent(p,4,known)).move.hole,1);
 const fallback=await adultChooseOpponent(p,4,unknown),advanced=await adultChooseOpponent(p,3,unreachableTable);
 assert.equal(fallback.exact,false);assert.equal(fallback.move.hole,advanced.move.hole);
 const noComparable={async actions(q){return key(q)===rootKey?root.map(m=>({...m,value:0})):moves(q).map(m=>({...m,value:null}))}};
 assert.equal((await adultChooseOpponent(p,4,noComparable)).move.hole,0);
 // Practice keeps the R17 shared level 4 (first legal losing move).
 assert.equal((await adultChooseOpponent(p,4,table,Math.random,true)).move.hole,0);
});

test('every prepared opening node exposes all confirmed first-player wins and all second-player replies',()=>{
 let multiple=0;
 for(const [path,[,,winning]] of Object.entries(data.tree)){
  const {board,turn}=researchPosition(data.initial,path),acts=moves(board).map(m=>({...m,value:Number(winning.includes(String(m.hole+1)))}));
  const wins=acts.filter(a=>a.value===1),expected=turn===0&&wins.length?wins:acts;
  assert.deepEqual(adultOpeningChoices(acts,turn,'strategy'),expected);
  assert.equal(adultOpeningChoices(acts,turn,'all'),acts);
  if(turn===0&&wins.length>1){multiple++;if(path.length<data.depth)for(const a of wins)assert.ok(path+String(a.hole+1) in data.tree);}
 }
 assert.ok(multiple>0);assert.deepEqual(adultOpeningChoices([{hole:4,value:1},{hole:5,value:1},{hole:1,value:0}],0,'strategy').map(a=>a.hole),[4,5]);
});
