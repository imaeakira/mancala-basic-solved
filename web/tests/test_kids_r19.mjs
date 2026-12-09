import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {loadProgress,saveProgress,starCount,spendableStars,SHOP_ITEMS,AVATAR_IDS,FREE_AVATARS,availableAvatars,canBuy,buyItem,recordWin,recordChallenge,awardBadge,TIP_IDS,growPet,growthStage,GROWTH_MAX,GROWTH_THRESHOLDS,FAVORITE_FOOD,foodPoints,feedPet,ownedChoices} from '../site/kids-core.mjs';
import {KID_AVATARS,seedSVG,foodSVG} from '../site/kids-art.mjs';
const store=raw=>{let x=JSON.stringify(raw);return {getItem:()=>x,setItem:(_,v)=>x=v}};
const item=id=>SHOP_ITEMS.find(x=>x.id===id);
test('R19 legacy paid ledger, all old growth points/stages, old purchases, stars and data round trip',()=>{
 for(let pts=0;pts<=8;pts++){
  const raw={avatar:'gem',growth:{gem:pts,shell:8,berry:3},wins:[20,2,1,3],badges:['lesson','tip48:trap','tip:two'],bonusStars:500,challengeWins:[2,3],challengeGames:[4,5],food:{cakeFood:2,berryFood:4},foodSpent:48,owned:['ribbon','mintCandy','apron','royal'],paid:{ribbon:2,mintCandy:2,apron:24,royal:160},clothes:'apron',accessory:'ribbon',stoneTheme:'mintCandy',boardTheme:'melonBoard',speed:'instant',speedVersion:2,teacherLongWin:true};
  const s=store(raw),p=loadProgress(s);for(const k of ['wins','badges','bonusStars','challengeWins','challengeGames','foodSpent','owned','paid','avatar','clothes','accessory','stoneTheme','boardTheme','teacherLongWin'])assert.deepEqual(p[k],raw[k]);assert.equal(p.growth.gem,pts);assert.equal(p.growth.shell,8);assert.equal(growthStage(pts),pts===8?2:pts>=3?1:0);assert.equal(starCount(p),529);assert.equal(spendableStars(p),293);assert.equal(p.food.cakeFood,2);assert.equal(p.food.berryFood,4);saveProgress(s,p);assert.deepEqual(loadProgress(s),p);
 }
});
test('R19 twelve companions, six free, three priced, three achievement gifts; no paid star changes for gifts',()=>{
 const p=loadProgress(store({bonusStars:800}));assert.equal(AVATAR_IDS.length,12);assert.deepEqual(Object.keys(KID_AVATARS),AVATAR_IDS);assert.deepEqual(availableAvatars(p),FREE_AVATARS);assert.equal(FREE_AVATARS.length,6);assert.equal(canBuy(p,item('acorn')),false);assert.equal(buyItem(p,'acorn'),false);
 for(const id of ['lagoon','coral','fern']){const before=spendableStars(p);assert.ok(buyItem(p,id));assert.equal(spendableStars(p),before-item(id).price);assert.ok(availableAvatars(p).includes(id));assert.equal(buyItem(p,id),false)}
 const before=spendableStars(p);recordChallenge(p,0,true,3,1);assert.ok(availableAvatars(p).includes('acorn'));assert.equal(p.teacherLongWin,false);assert.ok(!canBuy(p,item('nightCandy')));assert.equal(spendableStars(p),before+17);
 for(const id of TIP_IDS.slice(0,-1))awardBadge(p,`tip48:${id}`);assert.ok(!availableAvatars(p).includes('dusk'));assert.ok(!canBuy(p,item('crownFood')));awardBadge(p,'tip48:'+TIP_IDS.at(-1));assert.ok(availableAvatars(p).includes('dusk'));assert.ok(canBuy(p,item('crownFood')));
 for(let i=0;i<9;i++)awardBadge(p,'puzzle:q'+i);assert.ok(!availableAvatars(p).includes('cocoa'));awardBadge(p,'puzzle:q9');assert.ok(availableAvatars(p).includes('cocoa'));assert.equal(availableAvatars(p).length,12);
 const s=store({...p,avatar:'dusk'});assert.equal(loadProgress(s).avatar,'dusk');assert.equal(loadProgress(store({avatar:'fern'})).avatar,'petal');assert.equal(loadProgress(store({avatar:'acorn'})).avatar,'petal');assert.equal(loadProgress(store({avatar:'acorn',wins:[0,0,0,1]})).avatar,'acorn');
});
test('R19 six stages, favorite bonus for each avatar, growth is nondecreasing, food stock and memories stay separate',()=>{
 assert.deepEqual(GROWTH_THRESHOLDS,[0,3,8,16,30,50]);const p=loadProgress(store({bonusStars:10000,wins:[0,0,0,1],badges:TIP_IDS.map(id=>'tip48:'+id).concat(Array.from({length:10},(_,i)=>'puzzle:q'+i)),owned:['lagoon','coral','fern'],paid:{lagoon:45,coral:120,fern:240}}));const foods=SHOP_ITEMS.filter(x=>x.kind==='food');assert.equal(foods.length,10);assert.equal(GROWTH_MAX,50);
 for(const id of AVATAR_IDS){p.avatar=id;const food=item(FAVORITE_FOOD[id]);assert.ok(food);assert.equal(foodPoints(id,food),food.points+1);const before=spendableStars(p);assert.ok(buyItem(p,food.id));assert.equal(spendableStars(p),before-food.price);const r=feedPet(p,food.id);assert.equal(r.points,food.points+1);assert.equal(p.memories[id].fed,1);assert.equal(feedPet(p,food.id),null);const old=p.growth[id];assert.equal(growPet(p,2,'practice').points,old+2);assert.equal(p.memories[id].practice,1);assert.equal(growPet(p,100,'games').points,50);assert.equal(p.memories[id].games,1);assert.ok(buyItem(p,food.id));assert.equal(feedPet(p,food.id),null);assert.equal(p.food[food.id],1);p.food[food.id]=0;assert.equal(growthStage(p.growth[id]),5)}
 for(const id of AVATAR_IDS)assert.equal(p.growth[id],50);const s=store(p);assert.deepEqual(loadProgress(s),p);for(const food of foods)assert.ok(foodSVG(food.id).includes('data-food="'+food.id+'"'));
});
test('R19 catalog and model-derived price guide: measured scenarios, old prices unchanged, all items present, no random purchases',()=>{
 assert.equal(SHOP_ITEMS.length,43);assert.equal(new Set(SHOP_ITEMS.map(x=>x.id)).size,43);assert.deepEqual(Object.fromEntries(['set','accessory','clothes','food','companion','background'].map(k=>[k,SHOP_ITEMS.filter(x=>x.kind===k).length])),{set:9,accessory:8,clothes:7,food:10,companion:6,background:3});
 const p=loadProgress(store({bonusStars:1000}));for(const id of ['meadow','sunset','roseCandy','forestCandy'])assert.ok(buyItem(p,id));assert.deepEqual(ownedChoices(p,'background'),['meadow','sunset']);assert.ok(ownedChoices(p,'boardTheme').includes('roseBoard'));assert.ok(ownedChoices(p,'stoneTheme').includes('roseCandy'));assert.ok(!buyItem(p,'cosmos'));assert.ok(!buyItem(p,'nightCandy'));recordWin(p,3,0,4);assert.ok(canBuy(p,item('cosmos')));assert.equal(buyItem(p,'unknown'),false);
 const root=new URL('../',import.meta.url),guide=readFileSync(new URL('tests/fixtures/r19-price-guide.json',root),'utf8');assert.equal(execFileSync(process.execPath,['tools/price_guide_r19.mjs','tests/fixtures/r15/measure.json'],{cwd:root,encoding:'utf8'}),guide);const data=JSON.parse(guide);assert.equal(data.items.length,43);assert.equal(data.items.find(x=>x.id==='cosmos').days.short>30,true);
});
