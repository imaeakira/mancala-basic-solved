import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {moves,terminal} from '../site/model.mjs';
import {Table} from '../site/data.mjs';
import {adultMotionTiming} from '../site/app.mjs';
import {KID_SPEEDS,kidMotionStep,loadProgress,saveProgress,AVATAR_IDS,BOARD_THEMES,STONE_THEMES,planMove} from '../site/kids-core.mjs';
import {KID_AVATARS,seedSVG} from '../site/kids-art.mjs';
import {reviewContinuation} from '../site/kids-coach.mjs';
const base=new URL('../site/',import.meta.url);
const fetcher=async(url,opt={})=>{const b=await readFile(new URL(url,base)),m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':b.length}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
const table=new Table('./data/',{fetcher});
test('R8 all four per-stone timings, all legal counts, equal adult timing including cap',()=>{
 for(let n=1;n<=47;n++)for(const speed of KID_SPEEDS)assert.equal(kidMotionStep(n,speed),adultMotionTiming(n,speed).step,`${n}/${speed}`);
 assert.deepEqual(KID_SPEEDS.map(s=>kidMotionStep(1,s)),[390,195,100,0]);
});
test('R8 default side and normal, migrate old slow, migrate old stacked to side, save independent appearance and speed',()=>{
 const m=new Map(),storage={getItem:k=>m.get(k),setItem:(k,v)=>m.set(k,v)};
 let p=loadProgress(storage);assert.equal(p.layout,'side');assert.equal(p.speed,'normal');assert.equal(p.avatar,'petal');assert.equal(p.boardTheme,'wood');assert.equal(p.stoneTheme,'candy');
 m.set('mancala-kids-r3',JSON.stringify({layout:'stacked',speed:'slow',wins:[1,2,3,4],sound:false}));p=loadProgress(storage);assert.equal(p.layout,'side');assert.equal(p.speed,'normal');assert.equal(p.sound,false);assert.deepEqual(p.wins,[1,2,3,4]);
 Object.assign(p,{speed:'slow',layout:'side',avatar:'berry',boardTheme:'sky',stoneTheme:'jewel'});saveProgress(storage,p);assert.deepEqual(loadProgress(storage),p);
 m.set('mancala-kids-r3',JSON.stringify({speed:'instant',avatar:'x',boardTheme:'x',stoneTheme:'x'}));p=loadProgress(storage);assert.equal(p.speed,'instant');assert.equal(p.avatar,'petal');assert.equal(p.boardTheme,'wood');assert.equal(p.stoneTheme,'candy');
 assert.equal(BOARD_THEMES.length,3);assert.equal(STONE_THEMES.length,3);assert.equal(new Set(AVATAR_IDS.map(id=>seedSVG(KID_AVATARS[id]))).size,AVATAR_IDS.length);
});
test('R8 winning demonstration: exact actions from real table at every step, both seats and extra turns, 20 puzzles terminate with learner win',async()=>{
 const {puzzles}=JSON.parse(await readFile(new URL('content/kids-puzzles.json',base),'utf8'));let count=0,both=new Set(),bonus=0;
 for(const q of puzzles){let p=q.board,t=0,g=[0,0];for(let i=0;;i++){
   if(terminal(p)!==null){assert.equal(terminal(p)===1?t:1-t,0);break}
   assert.ok(i<250);const a=await table.actions(p),m=reviewContinuation(p,t,a);assert.ok(m);assert.equal(a.find(x=>x.hole===m.hole).value,t===0?1:0);if(t===1)assert.ok(a.every(x=>x.value===0));both.add(t);const plan=planMove(p,t,g,m.hole);bonus+=plan.kind==='again';count++;p=plan.board;t=plan.turn;g=plan.goals;
 }}assert.deepEqual([...both].sort(),[0,1]);assert.ok(bonus>0);console.log(`R8 exact demonstration: ${puzzles.length} positions, ${count} moves, ${bonus} extra turns`);
});
test('R8 demonstration never selects a guessed win or incomplete losing reply',()=>{
 const p=[1,0,0,1,3,2,0,0,0,0,0,3],a=moves(p);assert.equal(reviewContinuation(p,0,a.map(m=>({...m,value:null}))),null);assert.equal(reviewContinuation(p,1,a.map((m,i)=>({...m,value:i===0?null:0}))),null);assert.equal(reviewContinuation(p,1,a.map(m=>({...m,value:1}))),null);
 const w=a.map(m=>({...m,value:m.hole===4?1:null}));assert.equal(reviewContinuation(p,0,w).hole,4);assert.equal(reviewContinuation(p,0,a.map(m=>({...m,value:0}))),null);
});
