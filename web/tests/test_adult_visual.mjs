import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {INITIAL,sow,terminal,moveKind,flip,sum} from '../site/model.mjs';
import {adultSowFrames} from '../site/app.mjs';

test('all visual frames conserve stones and end at the authoritative model state (both seats, accumulated goals)',()=>{
 let seed=0x35b1c29d;
 const rand=n=>{seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return (seed>>>0)%n};
 const boards=[[...INITIAL]];
 for(let h=0;h<6;h++)for(let k=1;k<=47;k++){const b=Array(12).fill(0);b[h]=k;b[6]=1;boards.push(b)}
 for(let n=0;n<6000;n++){const b=Array(12).fill(0);for(let i=0,k=rand(49);i<k;i++)b[rand(12)]++;boards.push(b)}
 let checked=0,goal0=0,goal1=0,wrap=0,ends=0;
 for(const p of boards){if(terminal(p)!==null)continue;for(let h=0;h<6;h++){if(!p[h])continue;const m=sow(p,h);for(const turn of [0,1]){
  const goals=[Math.floor((48-sum(p))/2),Math.ceil((48-sum(p))/2)],before=p.slice(),beforeGoals=goals.slice();const f=adultSowFrames(p,goals,turn,m);
  assert.deepEqual(f.initial,[...p.slice(0,6),goals[turn],...p.slice(6),goals[1-turn]]);
  const lifted=f.initial.slice();lifted[h]=0;assert.deepEqual(f.lift,lifted);assert.equal(sum(f.lift)+p[h],48);
  let last=f.lift;assert.equal(f.drops.length,p[h]);for(let i=0;i<f.drops.length;i++){const {slot,ring}=f.drops[i];assert.equal(slot,m.path[i]);const next=last.slice();next[slot]++;assert.deepEqual(ring,next);assert.equal(sum(ring)+p[h]-i-1,48);last=ring;}
  assert.deepEqual(last,[...m.physical.slice(0,6),goals[turn]+m.goals[0],...m.physical.slice(6),goals[1-turn]+m.goals[1]]);
  const physical=last.slice(0,6).concat(last.slice(7,13));assert.deepEqual(m.board,m.same?physical:flip(physical));assert.deepEqual(p,before);assert.deepEqual(goals,beforeGoals);checked++;goal0+=m.last===6;goal1+=m.last===13;wrap+=m.path.includes(h);ends+=moveKind(m)==='end';
 }}}
 assert.ok(checked>40000&&goal0&&goal1&&wrap&&ends);console.log(`Checked ${checked} projections; own goal ${goal0}; other goal ${goal1}; wraps ${wrap}; terminal ${ends}`);
});

test('adult only: no new remote resources, no child asset imports',async()=>{
 const [html,css,app]=await Promise.all(['adult.html','style.css','app.mjs'].map(n=>readFile(new URL('../site/'+n,import.meta.url),'utf8')));
 assert.doesNotMatch(html,/(?:src|href)\s*=\s*['"](?:https?:)?\/\//i);assert.doesNotMatch(css,/@import|url\(\s*['"]?(?:https?:)?\/\//i);
 assert.doesNotMatch(app,/\b(?:fetch|import)\s*\(?\s*['"`](?:https?:)?\/\//i);assert.doesNotMatch(app,/kids(?:-core)?\.(?:mjs|css)|kids-puzzles\.json/);
 assert.deepEqual([...app.matchAll(/^import .* from ['"](.+?)['"]/gm)].map(m=>m[1]),['./model.mjs','./data.mjs','./ai.mjs','./config.mjs']);
});

import {adultMotionTiming,adultRetime} from '../site/app.mjs';
test('presentation budget: all legal stone counts and speed ordering',()=>{
 for(let n=1;n<=47;n++){
  const plans=['slow','normal','fast','instant'].map(s=>adultMotionTiming(n,s));
  assert.ok(plans[0].total<=3400+1e-9&&plans[1].total<=1800+1e-9&&plans[2].total<=900+1e-9);
  assert.ok(plans[0].total>plans[1].total&&plans[1].total>plans[2].total&&plans[2].total>0);
  assert.equal(plans[3].total,0);
  for(const p of plans.slice(0,3)){assert.ok(p.step>0&&p.lift>0&&p.hold>0);assert.equal(p.total,p.lift+n*p.step+p.hold);}
 }
 assert.equal(adultMotionTiming(4,'normal').total,1090);
 assert.equal(adultMotionTiming(47,'normal').total,1800);
});
test('mid-move retiming preserves lift, completed drops, flight and hold fraction',()=>{
 for(let n=1;n<=47;n++)for(const from of ['slow','normal','fast'])for(const to of ['slow','normal','fast']){
  const a=adultMotionTiming(n,from),b=adultMotionTiming(n,to);
  const close=(x,y)=>assert.ok(Math.abs(x-y)<1e-8,`${n} ${from}->${to}: ${x} vs ${y}`);
  close(adultRetime(a.lift/2,n,a,b),b.lift/2);
  for(let i=0;i<n;i++)for(const f of [0,.5,.99])close(adultRetime(a.lift+(i+f)*a.step,n,a,b),b.lift+(i+f)*b.step);
  close(adultRetime(a.total-a.hold/2,n,a,b),b.total-b.hold/2);
  close(adultRetime(a.total,n,a,b),b.total);
 }
});
