import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {loadProgress,saveProgress,starCount,spendableStars,buyItem,SHOP_ITEMS,ownedChoices,awardBadge,AVATAR_IDS,recordWin,winReward} from '../site/kids-core.mjs';
import {TIPS,tipQuestion,finishInTurn} from '../site/kids-coach.mjs';
import {moves,moveKind} from '../site/model.mjs';
import {KID_AVATARS,KID_CAST,KID_GUIDE,seedSVG,stickerSVG} from '../site/kids-art.mjs';
import {Table} from '../site/data.mjs';
const base=new URL('../site/',import.meta.url);
const fetcher=async(url,opt={})=>{const b=await readFile(new URL(url,base)),m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':b.length}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
test('R13 legacy records retained, purchases atomic, no duplicate or negative balance, old themes remain',()=>{
 const legacy={wins:[20,1,0,0],sideWins:[1,1],badges:['tip:count','tip:guard','lesson','opening4:1'],challengeGames:[2,3],challengeWins:[1,2],layout:'stacked',avatar:'mint',stoneTheme:'pearl',boardTheme:'sky'};
 const m=new Map([['mancala-kids-r3',JSON.stringify(legacy)]]),storage={getItem:k=>m.get(k),setItem:(k,v)=>m.set(k,v)};
 const p=loadProgress(storage);for(const k of ['wins','sideWins','badges','challengeGames','challengeWins','stoneTheme','boardTheme'])assert.deepEqual(p[k],legacy[k]);assert.equal(p.layout,'side');assert.equal(p.avatar,'shell');assert.equal(starCount(p),25);assert.equal(spendableStars(p),25);
 assert.ok(buyItem(p,'mintCandy'));assert.ok(buyItem(p,'ribbon'));assert.equal(buyItem(p,'ribbon'),false);assert.equal(buyItem(p,'sunCandy'),false);assert.equal(buyItem(p,'bad'),false);assert.equal(starCount(p),25);assert.equal(spendableStars(p),10);assert.deepEqual(ownedChoices(p,'accessory'),['ribbon']);
 p.accessory='ribbon';p.stoneTheme='mintCandy';saveProgress(storage,p);assert.deepEqual(loadProgress(storage),p);assert.ok(buyItem(p,'glasses'));assert.equal(spendableStars(p),0);assert.equal(buyItem(p,'flower'),false);recordWin(p,2,0,1);awardBadge(p,'tip48:guard');assert.equal(spendableStars(p),winReward(2,1)+1);assert.equal(starCount(p),26+winReward(2,1));assert.equal(p.badges.filter(x=>x==='tip:guard').length,1);
 m.set('mancala-kids-r3',JSON.stringify({...legacy,owned:[],accessory:'ribbon',stoneTheme:'mintCandy'}));const locked=loadProgress(storage);assert.equal(locked.accessory,'none');assert.equal(locked.stoneTheme,'candy');
});
test('R13 teaching answers match opening data and actual small complete table; trap and unsafe pass verified',async()=>{
 const d=JSON.parse(await readFile(new URL('content/kids-tips.json',base),'utf8')),opening=JSON.parse(await readFile(new URL('content/kids-opening.json',base),'utf8')),table=new Table('./data/',{fetcher});let count=0,exact=0;
 for(const tip of TIPS)for(let i=0;i<d.cards[tip.id].length;i++){const q=tipQuestion(d,tip.id,i);assert.ok(q);count++;const ms=moves(q.board);assert.ok(q.wins.every(h=>ms.some(m=>m.hole===h)));if(q.source==='opening_tree.tsv'){const node=opening.nodes[q.path];assert.equal(node.win,1);assert.deepEqual(q.board,node.board);assert.deepEqual(q.wins,node.wins.map(h=>h-1));assert.equal(q.board.reduce((a,b)=>a+b,0)+q.goals.reduce((a,b)=>a+b,0),48);exact++;}else{assert.equal(q.sample,'walk_mixed');assert.ok(!q.wins.includes(q.bad));if(q.n<=20){const a=await table.actions(q.board);assert.deepEqual(a.filter(m=>m.value===1).map(m=>m.hole),q.wins);assert.equal(a.find(m=>m.hole===q.bad).value,0);exact++;}const bad=ms.find(m=>m.hole===q.bad);if(tip.id==='trap')assert.equal(moveKind(bad),'again');if(tip.id==='guard'){assert.equal(moveKind(bad),'pass');assert.ok(finishInTurn(bad.board))}}
 }assert.equal(count,40);assert.equal(exact,40);assert.equal(tipQuestion({version:2},'start4',0),null);assert.equal(tipQuestion(d,'start4',8),null);
});
test('R13 local original artwork, accessories available only on own characters; distinct stickers',()=>{
 const ids=[...TIPS.map(t=>t.id),'friend0','friend1','friend2','friend3','first','second','challenge0','challenge1','lesson','daily','puzzle'];const art=ids.map(stickerSVG);assert.equal(new Set(art).size,ids.length);for(const s of art){assert.match(s,/stroke="#fff"/);assert.doesNotMatch(s,/<image|href=|<script/)}
 for(const a of SHOP_ITEMS.filter(x=>x.kind==='accessory')){for(const id of AVATAR_IDS)for(const mood of ['happy','think','joy','oops','cheer']){const svg=seedSVG({...KID_AVATARS[id],accessory:a.id},mood);assert.match(svg,new RegExp(`data-accessory="${a.id}"`));}for(const c of [...KID_CAST,KID_GUIDE])assert.doesNotMatch(seedSVG({...c,accessory:a.id}),/data-accessory=/)}
});
