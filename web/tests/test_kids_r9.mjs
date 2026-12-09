import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {moves,moveKind,terminal,actionValue,flip} from '../site/model.mjs';
import {planMove,fixedRing} from '../site/kids-core.mjs';
import {openingLessonNode,openingLessonNext,finishInTurn,exactRuleCue} from '../site/kids-coach.mjs';
import {Table} from '../site/data.mjs';
const base=new URL('../site/',import.meta.url);
const data=JSON.parse(await readFile(new URL('content/kids-opening.json',base),'utf8'));

test('R9 all supplied 5958 nodes: legal moves, every transition and exact action polarity, physical orientation and total',()=>{
 let checked=0,extra=0,pass=0;
 for(const [path,r] of Object.entries(data.nodes)){
  for(const learner of [1,2]){
   const a=openingLessonNode(data,path,learner),ms=moves(a.board);
   assert.equal(a.turn,r.seat===learner?0:1);assert.equal(a.learnerWin,learner===r.seat?r.win===1:r.win===0);
   assert.deepEqual(a.wins,r.wins.map(h=>h-1));assert.equal(a.boundary,path.length===data.depth);
   assert.equal(Boolean(a.wins.length),Boolean(r.win));
   if(a.boundary){for(const m of ms)assert.equal(openingLessonNext(data,path,m.hole,learner),null);continue}
   for(const m of ms){const n=openingLessonNext(data,path,m.hole,learner);assert.ok(n,path+m.hole);assert.deepEqual(n.node.board,m.board);assert.equal(actionValue(n.node.win,m.same),Number(a.wins.includes(m.hole)));assert.equal(n.node.learnerWin,a.turn===0?a.wins.includes(m.hole):!a.wins.includes(m.hole));
    const plan=planMove(a.board,a.turn,[0,0],m.hole);assert.deepEqual(plan.board,n.node.board);assert.equal(plan.turn,n.node.turn);assert.deepEqual(plan.frames.at(-1).ring,fixedRing(n.node.board,n.node.turn,plan.goals));checked++;if(m.same)extra++;else pass++;
   }
   for(let h=0;h<6;h++)if(!a.board[h])assert.equal(openingLessonNext(data,path,h,learner),null);
  }
 }assert.equal(checked,2*(Object.keys(data.nodes).length-1));assert.ok(extra&&pass);console.log(`R9 ${checked} edges in both learner perspectives`);
});
test('R9 both first-player wins and every opponent response; all eight second-player scenarios preserve win to boundary',()=>{
 assert.deepEqual(data.nodes[''].wins,[3]);assert.deepEqual(data.nodes['3'].wins,[5,6]);
 const first=data.firstTurns;assert.equal(first.length,10);assert.deepEqual(first.filter(x=>x.firstWin).map(x=>x.path),['35','36']);
 let leaf=0;function walk(path,learner){const n=openingLessonNode(data,path,learner);assert.ok(n.learnerWin,path);if(n.boundary){leaf++;return}
  const hs=n.turn===0?n.wins:moves(n.board).map(m=>m.hole);assert.ok(hs.length);for(const h of hs)walk(openingLessonNext(data,path,h,learner).path,learner);
 }
 walk('',1);for(const s of first.filter(x=>!x.firstWin)){const n=openingLessonNode(data,s.path,2);assert.equal(n.turn,0);assert.ok(n.wins.length);walk(s.path,2)}console.log(`R9 ${leaf} certified practice leaves`);assert.equal(leaf,762);
});
test('R9 missing/mismatched child cannot advance, depth limit never invents a child',()=>{
 const broken=structuredClone(data);delete broken.nodes['3'];assert.equal(openingLessonNext(broken,'',2,1),null);broken.nodes['3']=structuredClone(data.nodes['3']);broken.nodes['3'].seat=2;assert.equal(openingLessonNext(broken,'',2,1),null);assert.equal(openingLessonNext(data,'11111',0,1),null);
});
const fetcher=async(url,opt={})=>{const b=await readFile(new URL(url,base)),m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':b.length}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
const table=new Table('./data/',{fetcher});
test('R9 exact finish and opponent-finish certificates agree with the small solved table',async()=>{
 const {puzzles}=JSON.parse(await readFile(new URL('content/kids-puzzles.json',base),'utf8'));let wins=0,losses=0,extra=0;
 // Include all 20 puzzles and every legal descendant for two additional plies.
 const seen=new Map();function visit(p,depth){if(terminal(p)!==null||seen.has(p.join(',')))return;seen.set(p.join(','),p);if(depth)for(const m of moves(p))visit(m.board,depth-1)}for(const q of puzzles)visit(q.board,2);
 visit([0,0,0,0,0,1,1,0,0,0,0,0],2);visit([1,0,0,1,3,2,0,0,0,0,0,3],2);
 for(const p of seen.values()){
  const a=await table.actions(p);assert.ok(a.length&&a.every(x=>x.value===0||x.value===1));
  for(const m of moves(p)){const cue=exactRuleCue(p,m.hole),v=a.find(x=>x.hole===m.hole).value;
   if(cue.startsWith('この')){assert.equal(v,1);wins++;if(moveKind(m)==='again')extra++}
   if(cue.startsWith('あいて')){assert.equal(v,0);losses++}
  }
 }assert.ok(wins&&losses&&extra);console.log(`R9 ${seen.size} local positions, ${wins} win certificates (${extra} extra-turn), ${losses} loss certificates`);
});
