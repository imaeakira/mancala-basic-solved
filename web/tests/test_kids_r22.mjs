import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {boardNumber,holeNumber,openingPathNumbers,planMove,orientNumber,SHOP_ITEMS,SHOP_KINDS,sortedShopItems} from '../site/kids-core.mjs';
import {moveComment} from '../site/kids-coach.mjs';
const read=name=>JSON.parse(readFileSync(new URL(`../site/content/kids-${name}.json`,import.meta.url),'utf8'));

test('R22 official numbers describe the physical ring, for both movers including either goal and wraps',()=>{
 for(let turn=0;turn<2;turn++)for(let slot=0;slot<14;slot++){
  assert.equal(boardNumber(slot),slot+1);assert.equal(holeNumber(slot,turn),(slot+7*turn)%14+1);
  assert.equal(orientNumber(slot+1,turn+1),(slot+7*turn)%14+1);
 }
 for(let turn=0;turn<2;turn++)for(let h=0;h<6;h++)for(let count=1;count<=42;count++){
  const board=Array(12).fill(0);board[h]=count;board[6]=1;
  const plan=planMove(board,turn,[0,0],h),start=h+7*turn+1,end=(start-1+count)%14+1;
  assert.equal(plan.source+1,start);assert.equal(plan.frames.at(-1).to+1,end);
  assert.equal(moveComment('あいて',{board,hole:h},plan),`あいては ${start}ばんから ${count}こ。 さいごは ${end}ばん${[7,14].includes(end)?'の ゴール':''}！`);
 }
});

test('R22 all 5958 opening positions: explicit display metadata agrees with JS replay and both views',()=>{
 const d=read('opening');assert.equal(Object.keys(d.nodes).length,5958);
 for(const [path,node] of Object.entries(d.nodes)){
  assert.deepEqual(node.displayPath,openingPathNumbers(path,1),path);
  assert.deepEqual(openingPathNumbers(path,2),node.displayPath.map(n=>(n+6)%14+1),path);
  assert.deepEqual(node.displayWins,node.wins.map(h=>h+7*(node.seat-1)),path);
  assert.deepEqual(openingPathNumbers(path),openingPathNumbers(path,node.seat),path);
 }
 for(const item of d.firstTurns)assert.deepEqual(item.displayPath,openingPathNumbers(item.path,1));
});

test('R22 all tips and quizzes use visible lower-seat numbers, including preceding upper-seat moves',()=>{
 const tips=Object.values(read('tips').cards).flat(),quizzes=read('puzzles').puzzles;
 assert.equal(tips.length,40);assert.equal(quizzes.length,120);
 for(const q of tips){assert.deepEqual(q.displayWins,q.wins.map(h=>h+1));if('bad'in q)assert.equal(q.displayBad,q.bad+1);if('path'in q)assert.deepEqual(q.displayPath,openingPathNumbers(q.path));}
 for(const q of quizzes)assert.deepEqual(q.displayWins,q.winning);
 assert.deepEqual(openingPathNumbers('34'),[10,11]);assert.deepEqual(openingPathNumbers('35',2),[10,12]);
});

test('R22 all-shop groups are contiguous, in tab order; catalog prices and tie order are independent of filters',()=>{
 const all=sortedShopItems('all');assert.equal(all.length,43);assert.deepEqual([...new Set(all.map(x=>x.kind))],SHOP_KINDS.map(([k])=>k));
 for(const [k] of SHOP_KINDS){const group=all.filter(x=>x.kind===k);assert.deepEqual(group,sortedShopItems(k));assert.deepEqual(group,[...SHOP_ITEMS.filter(x=>x.kind===k)].sort((a,b)=>(a.gift?Infinity:a.price)-(b.gift?Infinity:b.price)));}
});
