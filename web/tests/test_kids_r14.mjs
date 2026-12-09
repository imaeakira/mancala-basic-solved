import assert from 'node:assert/strict';
import {test} from 'node:test';
import {SHOP_ITEMS,BOARD_THEMES,STONE_THEMES,ownedChoices,loadProgress,saveProgress,buyItem,starCount,spendableStars,LEGACY_PRICES} from '../site/kids-core.mjs';
const key='mancala-kids-r3';
const items=SHOP_ITEMS.filter(x=>x.kind==='set'&&Object.hasOwn(LEGACY_PRICES,x.id));
function storageOf(raw){let value=JSON.stringify(raw);return {getItem:k=>k===key?value:null,setItem:(k,v)=>{assert.equal(k,key);value=v}}}
const legacy={wins:[5,4,3,2],sideWins:[6,8],badges:['lesson','tip:count'],challengeWins:[1,2],challengeGames:[2,3],avatar:'gem',boardTheme:'sky',stoneTheme:'pearl',accessory:'ribbon',sound:false,speed:'instant',owned:['ribbon']};
test('R14 old set IDs and actual historical charges remain, both entitlements derive from a single ID',()=>{
 assert.deepEqual(items.map(x=>[x.id,LEGACY_PRICES[x.id]]),[['mintCandy',2],['berryCandy',3],['sunCandy',4]]);
 assert.deepEqual(items.map(x=>x.stoneTheme),items.map(x=>x.id));
 assert.equal(new Set([...BOARD_THEMES,...items.map(x=>x.boardTheme)]).size,6);
 assert.equal(new Set([...STONE_THEMES,...items.map(x=>x.stoneTheme)]).size,6);
 for(let mask=0;mask<8;mask++){
  const bought=items.filter((x,i)=>mask&(1<<i));const raw={...legacy,owned:['ribbon',...bought.map(x=>x.id)]};
  const store=storageOf(raw),p=loadProgress(store);assert.deepEqual(p.owned,raw.owned);
  for(const field of ['wins','sideWins','badges','challengeWins','challengeGames','avatar','boardTheme','stoneTheme','accessory','sound'])assert.deepEqual(p[field],raw[field]);
  assert.equal(starCount(p),16);assert.equal(spendableStars(p),14-bought.reduce((sum,x)=>sum+LEGACY_PRICES[x.id],0));
  assert.deepEqual(ownedChoices(p,'boardTheme'),bought.map(x=>x.boardTheme));assert.deepEqual(ownedChoices(p,'stoneTheme'),bought.map(x=>x.stoneTheme));
  saveProgress(store,p);assert.deepEqual(loadProgress(store),p);
 }
});
test('R14 one charge per set, locks and insufficient stars, independent selection and old records',()=>{
 const s=storageOf({wins:[9,0,0,0]}),p=loadProgress(s);assert.equal(buyItem(p,'berryCandy'),false);assert.equal(buyItem(p,'melonBoard'),false);assert.equal(buyItem(p,'mintCandy'),true);assert.equal(buyItem(p,'mintCandy'),false);assert.equal(spendableStars(p),0);assert.equal(starCount(p),9);
 assert.deepEqual(ownedChoices(p,'boardTheme'),['melonBoard']);assert.deepEqual(ownedChoices(p,'stoneTheme'),['mintCandy']);
 for(const boardTheme of ['melonBoard','sky'])for(const stoneTheme of ['mintCandy','pearl']){p.boardTheme=boardTheme;p.stoneTheme=stoneTheme;saveProgress(s,p);assert.deepEqual(loadProgress(s),p)}
 const locked=loadProgress(storageOf({boardTheme:'melonBoard',stoneTheme:'mintCandy'}));assert.equal(locked.boardTheme,'wood');assert.equal(locked.stoneTheme,'candy');
});
