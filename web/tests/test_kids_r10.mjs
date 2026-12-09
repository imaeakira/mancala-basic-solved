import {test} from 'node:test';
import assert from 'node:assert/strict';
import {AVATAR_IDS,loadProgress,saveProgress,STORAGE_KEY} from '../site/kids-core.mjs';
import {KID_AVATARS,KID_CAST,KID_GUIDE,KID_ME,seedSVG} from '../site/kids-art.mjs';
const rgb=c=>c.slice(1).match(/../g).map(x=>parseInt(x,16));
const body=svg=>svg.match(/data-character-body="" d="([^"]+)" fill="([^"]+)"/).slice(1);
test('R10 migrate removed avatar IDs and preserve all other progress',()=>{
 for(const [old,id] of Object.entries({mint:'shell',sun:'gem',lilac:'berry',petal:'petal',unknown:'petal'})){
  const m=new Map([[STORAGE_KEY,JSON.stringify({avatar:old,boardTheme:'sky',stoneTheme:'pearl',wins:[1,2,3,4],sound:false})]]),storage={getItem:k=>m.get(k),setItem:(k,v)=>m.set(k,v)};
  const p=loadProgress(storage);assert.equal(p.avatar,id);assert.equal(p.boardTheme,'sky');assert.equal(p.stoneTheme,'pearl');assert.deepEqual(p.wins,[1,2,3,4]);assert.equal(p.sound,false);saveProgress(storage,p);assert.deepEqual(loadProgress(storage),p);
 }
});
test('R10 player-only silhouettes and colors, disjoint from all opponents and guide in every mood',()=>{
 assert.deepEqual(AVATAR_IDS,Object.keys(KID_AVATARS));assert.equal(KID_AVATARS.petal,KID_ME);
 const cast=[...KID_CAST,KID_GUIDE],avatars=Object.values(KID_AVATARS);
 assert.equal(new Set([...cast,...avatars].map(c=>c.kind)).size,cast.length+avatars.length);
 for(const mood of ['happy','think','joy','oops','cheer']){
  const ds=avatars.map(c=>body(seedSVG(c,mood))[0]);assert.equal(new Set(ds).size,avatars.length);
  for(const c of avatars)for(const o of cast){
   const [path,fill]=body(seedSVG(c,mood)),[other,otherFill]=body(seedSVG(o,mood));
   assert.notEqual(path,other);assert.ok(Math.hypot(...rgb(fill).map((n,i)=>n-rgb(otherFill)[i]))>=85,`${c.kind}/${o.kind}`);
  }
 }
});
test('R10 head ornaments and silhouettes do not change with expressions; flower has two independent roots',()=>{
 for(const c of [...KID_CAST,KID_GUIDE,...Object.values(KID_AVATARS)]){
  const geometry=m=>seedSVG(c,m).match(/data-(?:head-ornament|character-body)="" d="[^"]+"/g);
  assert.ok(geometry('happy').length>=2);for(const m of ['think','joy','oops','cheer'])assert.deepEqual(geometry(m),geometry('happy'));
  if(c.kind==='bud')assert.equal(geometry('happy').length,3);
 }
});
