// R28: teacher and adult master share the same selection. Purple hints retain their independent count rule.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {Table} from '../site/data.mjs';
import {moves,terminal,sum,actionValue,moveKind} from '../site/model.mjs';
import {kidChoose,kidActions,positionOutcome,hintAdvice,gentleMove} from '../site/kids-coach.mjs';
import {shallow,advancedSearch} from '../site/ai.mjs';
import {adultChooseOpponent} from '../site/app.mjs';
const base=new URL('../site/',import.meta.url);
const fetcher=async(url,opt={})=>{let b;try{b=await readFile(new URL(url,base))}catch{return new Response('',{status:404})}const m=new Headers(opt.headers).get('Range')?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':String(b.length)}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
const table=new Table('./data/',{fetcher,persistent:false,prefetch:false,cacheSize:1200});
const memo=new Map();
// Independent exact continuation above the bundled 20-stone boundary. The
// recursion uses only legal moves, terminal rules and the actual bundled table.
async function solve(p){const term=terminal(p);if(term!==null)return term;const key=p.join();if(memo.has(key))return memo.get(key);let v;if(sum(p)<=20){v=(await table.lookup(p)).value;assert.ok(v===0||v===1,`missing local ${p}`)}else{v=0;for(const m of moves(p)){if(actionValue(await solve(m.board),m.same)===1){v=1;break}}}memo.set(key,v);return v}
const full={lookup:async p=>({value:await solve(p)}),actions:async p=>{const out=[];for(const m of moves(p))out.push({...m,value:actionValue(await solve(m.board),m.same)});return out}};
const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};

test('R28 real table: teacher and adult master match on wins, all losses, and unreadable replies',async()=>{
 let losing=0,winning=0,trap=0,ratioDiff=0;
 for(let seed=1;seed<=12;seed++){
  let p=Array(12).fill(1),turn=0;const rand=rng(seed);
  for(let ply=0;terminal(p)===null;ply++){
   assert.ok(ply<500);const a=await kidActions(p,table);assert.ok(a.every(x=>x.value===0||x.value===1));let m;
   if(turn===1){const outcome=positionOutcome(p,a),r=await kidChoose(p,4,table,rng(seed+ply)),adult=await adultChooseOpponent(p,4,table,rng(seed+ply));assert.deepEqual(r,adult);assert.equal(r.exact,true);
    if(outcome===0){losing++;const scores=[];for(const x of a){if(x.same||terminal(x.board)!==null){scores.push(-1);continue}const reply=await table.actions(x.board);scores.push(reply.length&&reply.every(y=>y.value!==null)?reply.filter(y=>y.value===0).length/reply.length:-1)}const best=Math.max(...scores);assert.equal(r.move.hole,best>=0?a[scores.indexOf(best)].hole:a[0].hole);if(best>=0)trap++;const advice=await hintAdvice(a,table);if(advice.kind==='resist'&&!advice.holes.includes(r.move.hole))ratioDiff++}
    else{winning++;assert.equal(a.find(x=>x.hole===r.move.hole).value,1);assert.equal(r.move.hole,(a.find(x=>x.value===1&&moveKind(x)==='end')||a.find(x=>x.value===1)).hole)}m=r.move;
   }else{const w=a.filter(x=>x.value===1);m=w.length&&rand()<.9?w[Math.floor(rand()*w.length)]:a[Math.floor(rand()*a.length)]}
   p=m.board;if(!m.same)turn=1-turn;
  }
 }
 console.log('R28 exact verified moves', {losing,winning,trap,ratioDiff});assert.ok(losing>0&&winning>0&&trap>0);
 const p=[0,1,0,0,0,2,2,1,1,0,0,1],a=await kidActions(p,table);assert.deepEqual(await hintAdvice(a,table),{kind:'resist',holes:[1],count:3});
 // Table.actions always returns one row per legal move, even on I/O failure.
 const board=Array(12).fill(3),off={actions:async p=>moves(p).map(m=>({...m,value:null,reason:'test offline'})),lookup:async()=>({value:null})};
 const partial={actions:async p=>moves(p).map((m,i)=>({...m,value:i===0?null:0}))};
 for(const reader of [off,partial]){const r=await kidChoose(board,4,reader,rng(123)),adult=await adultChooseOpponent(board,4,reader,rng(123));assert.deepEqual(r,adult);assert.equal(r.exact,false);assert.deepEqual(r.move,advancedSearch(board).move);assert.match(r.note,/上級の読みで代行/);}
 // If at least one winning action is certified, it takes priority over unknowns.
 const mixed={actions:async p=>moves(p).map((m,i)=>({...m,value:i===1?1:null}))};
 const r=await kidChoose(board,4,mixed,rng(44));assert.deepEqual(r,await adultChooseOpponent(board,4,mixed,rng(44)));assert.equal(r.exact,true);assert.equal(r.move.hole,1);
});

test('R28 losing-seat 1- and 2-stone game comparison: shared master vs mame and leftmost fallback',async()=>{
 const rows=[];
 for(const n of [1,2]){
  assert.equal(await solve(Array(12).fill(n)),1);
  for(const policy of ['random','depth1','90%optimal']){
   const counts={teacher:0,mame:0,left:0};let positions=0;
   for(const mode of Object.keys(counts))for(let seed=1;seed<=32;seed++){
    let board=Array(12).fill(n),turn=0,plies=0;const op=rng(seed),own=rng(seed^0x1234abcd);
    while(terminal(board)===null){assert.ok(++plies<500);let m;
     if(turn===0){const ms=moves(board);if(policy==='random')m=ms[Math.floor(op()*ms.length)];else if(policy==='depth1')m=shallow(board,1);else{const a=await full.actions(board),win=a.filter(x=>x.value===1);m=win.length&&op()<.9?win[Math.floor(op()*win.length)]:ms[Math.floor(op()*ms.length)]}}
     else if(mode==='mame')m=gentleMove(board,own);
     else{const a=await full.actions(board);if(mode==='teacher'){const r=await kidChoose(board,4,full,own);assert.ok(r.exact);if(positionOutcome(board,a)===0){positions++;assert.deepEqual(r,await adultChooseOpponent(board,4,full,rng(seed)))}else assert.equal(a.find(x=>x.hole===r.move.hole).value,1);m=r.move}else m=a.find(x=>x.value===1&&moveKind(x)==='end')||a.find(x=>x.value===1)||moves(board)[0]}
     board=m.board;if(!m.same)turn=1-turn;
    }
    if((terminal(board)===1?turn:1-turn)===1)counts[mode]++;
   }
   rows.push({n,policy,games:32,...counts,losingPositions:positions});console.log(JSON.stringify(rows.at(-1)));
  }
 }
 for(const n of [1,2]){const r=rows.filter(x=>x.n===n);assert.ok(r.reduce((s,x)=>s+x.teacher-x.mame,0)>=0,JSON.stringify(r));assert.ok(r.reduce((s,x)=>s+x.teacher-x.left,0)>=0,JSON.stringify(r))}
 console.log('R28 exact continuation memo entries',memo.size);
});
