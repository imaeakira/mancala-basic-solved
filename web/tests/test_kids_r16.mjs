import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {readFile} from 'node:fs/promises';
import {execFileSync} from 'node:child_process';
import {WIN_REWARDS,CHALLENGE_REWARDS,loadProgress,saveProgress,starCount,spendableStars,planMove,recordWin,recordChallenge} from '../site/kids-core.mjs';
import {tipCertifiedReply,openingLessonNode,openingLessonNext} from '../site/kids-coach.mjs';
import {moves,terminal,actionValue} from '../site/model.mjs';
import {Table} from '../site/data.mjs';
const root=new URL('../',import.meta.url),base=new URL('site/',root);
const load=p=>JSON.parse(readFileSync(new URL(p,root),'utf8'));
const tips=load('tests/fixtures/kids_tips_r16.json'),opening=load('site/content/kids-opening.json');
const fetcher=async(url,opt={})=>{const b=await readFile(new URL(url,base)),m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':b.length}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
const local=new Table('./data/',{fetcher});
test('R16 exact generation from test fixtures; both prizes and rates increase by length, rates also by strength',()=>{
 const old=load('tests/fixtures/r15/rewards.json'),r=load('tests/fixtures/r16/rewards.json');
 assert.equal(execFileSync(process.execPath,['tools/rewards_r16.mjs'],{cwd:root,encoding:'utf8'}),readFileSync(new URL('tests/fixtures/r16/rewards.json',root),'utf8'));
 assert.deepEqual(r.rewards,WIN_REWARDS);assert.deepEqual(r.challengeRewards,CHALLENGE_REWARDS);
 for(const [k,rate] of [['rewards','actualStarsPerMinute'],['challengeRewards','challengeActualStarsPerMinute']])for(let n=0;n<4;n++)for(let i=0;i<4;i++){
  const a=r.detail[n*4+i],prize=r[k][n][i];assert.ok(prize>=old[k][n][i]);
  if(n){assert.ok(prize>r[k][n-1][i]);assert.ok(a[rate]>r.detail[(n-1)*4+i][rate]);}
  if(i)assert.ok(a[rate]>r.detail[n*4+i-1][rate]);
  assert.ok(Math.abs(a[rate]-prize*60*a.winRate/a.seconds)<1e-10);
 }
});
test('R16 historic stars and paid goods do not change when future rewards change',()=>{
 const raw={wins:[21,5,2,4],badges:['lesson','tip48:trap'],bonusStars:268,challengeWins:[1,2],challengeGames:[3,4],sideWins:[18,14],owned:['ribbon','mintCandy','apron'],paid:{ribbon:2,mintCandy:9,apron:24},foodSpent:36,food:{cakeFood:1},avatar:'gem',growth:{gem:8},clothes:'apron',accessory:'ribbon',stoneTheme:'mintCandy',boardTheme:'melonBoard',teacherLongWin:true};
 let value=JSON.stringify(raw);const s={getItem:()=>value,setItem:(_,v)=>{value=v}},p=loadProgress(s);
 assert.equal(starCount(p),302);assert.equal(spendableStars(p),231);assert.deepEqual(p.paid,raw.paid);assert.equal(p.growth.gem,8);saveProgress(s,p);assert.deepEqual(loadProgress(s),p);
 assert.equal(recordWin(p,3,0,2),13);assert.equal(recordChallenge(p,1,true,3,2),18);assert.equal(starCount(p),333);assert.equal(spendableStars(p),262);
});
test('R16 all wrong branches of four <=10-stone examples: free learner moves, exact opponent wins, actual terminal loss',async()=>{
 let states=0,ends=0,replies=0,bonus=0;const seen=new Set();
 async function walk(board,turn){const key=`${turn}:${board}`;if(seen.has(key))return;seen.add(key);states++;
  const t=terminal(board);if(t!==null){assert.equal(t===1?turn:1-turn,1);ends++;return}
  const proof=await local.lookup(board);assert.equal(proof.value,turn===1?1:0,key);
  let ms=moves(board);if(turn===1){const m=await tipCertifiedReply(board,local);assert.ok(m,key);const a=await local.actions(board);assert.equal(a.find(x=>x.hole===m.hole).value,1);ms=[m];replies++}
  for(const m of ms){if(m.same&&turn===0)bonus++;await walk(m.board,m.same?turn:1-turn)}
 }
 for(const q of Object.values(tips.cards).flat().filter(q=>q.n<=10))for(const m of moves(q.board).filter(m=>!q.wins.includes(m.hole)))await walk(m.board,m.same?0:1);
 assert.ok(ends&&replies&&bonus);console.log(`R16 local exact continuations: ${states} states, ${replies} replies, ${ends} terminal losses, ${bonus} learner bonus moves`);
});
test('R16 opening data used only at valid edges; all losing learner choices preserve opponent win to boundary',async()=>{
 let states=0,leaves=0,replies=0;const noTable={actions:async()=>{throw Error('offline')}};
 async function walk(path,learner){const a=openingLessonNode(opening,path,learner);states++;assert.equal(a.learnerWin,false);if(a.boundary){if(a.turn===1)assert.equal(await tipCertifiedReply(a.board,noTable,opening,path,learner),null);leaves++;return}
  let hs=moves(a.board).map(m=>m.hole);if(a.turn===1){const m=await tipCertifiedReply(a.board,noTable,opening,path,learner);assert.ok(m);assert.ok(a.wins.includes(m.hole));hs=[m.hole];replies++}
  for(const h of hs)await walk(openingLessonNext(opening,path,h,learner).path,learner);
 }
 for(const q of Object.values(tips.cards).flat().filter(q=>typeof q.path==='string')){const a=opening.nodes[q.path];for(const m of moves(q.board).filter(m=>!q.wins.includes(m.hole)))await walk(q.path+String(m.hole+1),a.seat)}
 assert.ok(leaves&&replies);console.log(`R16 opening continuations: ${states} nodes, ${replies} certified replies, ${leaves} depth-limit stops`);
});
test('R16 no guessing from unknown values or a damaged opening edge, even with a legal action available',async()=>{
 const q=tips.cards.trap[0],p=planMove(q.board,0,q.goals,q.bad);assert.equal(p.turn,0);const m=moves(p.board)[0];assert.equal(await tipCertifiedReply(p.board,{actions:async()=>[{hole:m.hole,value:null}]}),null);
 assert.equal(await tipCertifiedReply(p.board,{actions:async()=>{throw Error('offline')}}),null);
 const path='1',learner=1,a=openingLessonNode(opening,path,learner);assert.equal(a.turn,1);assert.equal(a.win,1);const broken={...opening,nodes:{...opening.nodes}};for(const h of a.wins)delete broken.nodes[path+String(h+1)];assert.equal(await tipCertifiedReply(a.board,{actions:async()=>{throw Error('no table')}},broken,path,learner),null);
});
