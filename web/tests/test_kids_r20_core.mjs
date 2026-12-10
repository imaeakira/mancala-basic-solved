import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {loadProgress,saveProgress,STORAGE_KEY,exportProgress,parseProgress,RECORD_FORMAT,RECORD_VERSION,starCount,spendableStars,rewardPractice,awardBadge,rememberMistake,forgetMistake,noteKey,COUNTING_QUESTIONS,lastLanding,SHOP_ITEMS,SHOP_KINDS,sortedShopItems,TIP_IDS} from '../site/kids-core.mjs';
import {sow,validate,terminal} from '../site/model.mjs';

const store=value=>{const map=new Map(value?[[STORAGE_KEY,JSON.stringify(value)]]:[]);return {getItem:k=>map.get(k)??null,setItem:(k,v)=>map.set(k,v),clear:()=>map.clear()}};
const legacy=JSON.parse(readFileSync(new URL('./fixtures/r20/record-v1.json',import.meta.url),'utf8'));

test('R20 complete record export, delete, import and real persistence roundtrip includes new progress and old daily stars',()=>{
 const storage=store(legacy.progress),p=loadProgress(storage);
 rewardPractice(p,'tipq:guard:0');rewardPractice(p,'tipq:guard:6');rewardPractice(p,'count:c03');
 const board=p.notes[0].board;rewardPractice(p,'note:'+noteKey(board));forgetMistake(p,board);
 const before=structuredClone(p),stars=starCount(p),available=spendableStars(p),text=exportProgress(p);
 assert.equal(JSON.parse(text).format,RECORD_FORMAT);assert.equal(JSON.parse(text).version,RECORD_VERSION);assert.deepEqual(p,before,'export is read-only');
 storage.clear();assert.equal(starCount(loadProgress(storage)),0);
 const restored=parseProgress(text);assert.deepEqual(restored,before);assert.equal(starCount(restored),stars);assert.equal(spendableStars(restored),available);
 saveProgress(storage,restored);assert.deepEqual(loadProgress(storage),before);
 assert.ok(restored.badges.includes('daily:2026-12-09'));assert.ok(restored.badges.includes('tip:two'));assert.equal(restored.growth.gem,50);assert.equal(restored.memories.gem.practice,13);assert.equal(restored.food.cakeFood,2);assert.equal(restored.paid.ribbon,2);assert.equal(restored.notesArchive.length,1);assert.deepEqual(restored.tipProgress.guard,[0,6]);
});

test('R20 version-one export migrates without reducing or regranting stars, stages, purchases or completed lessons/cards',()=>{
 const p=parseProgress(JSON.stringify(legacy)),raw=legacy.progress;
 for(const key of ['wins','sideWins','challengeWins','challengeGames','badges','bonusStars','owned','paid','foodSpent','avatar','clothes','accessory','boardTheme','stoneTheme','sound','speed','notes'])assert.deepEqual(p[key],raw[key]);
 assert.equal(starCount(p),raw.wins.reduce((s,n)=>s+n,0)+raw.badges.length+raw.bonusStars);
 for(const [id,points] of Object.entries(raw.growth))assert.equal(p.growth[id],points);
 const before=exportProgress(p);for(let i=0;i<4;i++)assert.equal(rewardPractice(p,`lesson:${i}`).earned,false);for(let i=0;i<8;i++)assert.equal(rewardPractice(p,`tipq:trap:${i}`).earned,false);assert.equal(rewardPractice(p,'puzzle:r17-001').earned,false);assert.equal(rewardPractice(p,'opening4:1').earned,false);assert.equal(exportProgress(p),before);
 assert.deepEqual(p.tipProgress.trap,[0,1,2,3,4,5,6,7]);
});

test('R20 rejects broken, unrelated, incomplete and unsupported records before any saved state changes',()=>{
 const p=loadProgress(store(legacy.progress)),storage=store(p),before=storage.getItem(STORAGE_KEY),valid=JSON.parse(exportProgress(p));
 const cases=['broken','null','[]','{}',JSON.stringify({format:'another-game',version:2,progress:p}),JSON.stringify({...valid,version:99}),JSON.stringify({...valid,version:'2'})];
 const mutations=[r=>delete r.progress.wins,r=>r.progress.wins[0]=-1,r=>r.progress.bonusStars='600',r=>r.progress.food.cakeFood=1.5,r=>r.progress.growth.gem=51,r=>r.progress.memories.gem.fed=-2,r=>r.progress.notes[0].board=[1],r=>r.progress.notes[0].hole=4.5,r=>r.progress.tipProgress.trap=[9],r=>r.progress.paid.ribbon=Number.MAX_SAFE_INTEGER+1,r=>r.progress.owned.push('unknown'),r=>r.progress.badges.push(r.progress.badges[0]),r=>r.progress.food.cakeFood=null,r=>r.progress.avatar='fern',r=>r.progress.challengeWins[0]=99,r=>r.progress.sound='false'];
 for(const change of mutations){const value=structuredClone(valid);change(value);cases.push(JSON.stringify(value))}
 for(const text of cases){assert.throws(()=>parseProgress(text),Error,text.slice(0,100));assert.equal(storage.getItem(STORAGE_KEY),before)}
 assert.deepEqual(parseProgress(JSON.stringify(valid)),p);
});

test('R20 unified once-only exercise rewards and completion stickers add exactly one star and growth per first answer',()=>{
 const p=loadProgress(null);for(let i=0;i<4;i++){const stars=starCount(p),pts=p.growth.petal;const r=rewardPractice(p,`lesson:${i}`);assert.equal(r.earned,true);assert.equal(r.stars,1);assert.equal(r.amount,1);assert.equal(starCount(p),stars+1);assert.equal(p.growth.petal,pts+1);assert.equal(p.badges.includes('lesson'),i===3)}
 assert.equal(starCount(p),4);assert.equal(p.bonusStars,3);
 for(const i of [7,0,3,1,6,2,5,4]){const stars=starCount(p),pts=p.growth.petal;rewardPractice(p,`tipq:guard:${i}`);assert.equal(starCount(p),stars+1);assert.equal(p.growth.petal,pts+1);assert.equal(p.badges.includes('tip48:guard'),i===4)}
 assert.deepEqual(p.tipProgress.guard,[0,1,2,3,4,5,6,7]);assert.equal(starCount(p),12);assert.equal(p.badges.filter(x=>x==='tip48:guard').length,1);
 for(const id of ['puzzle:q1','opening4:2','count:c01']){const stars=starCount(p);assert.equal(rewardPractice(p,id).earned,true);assert.equal(starCount(p),stars+1);const snapshot=exportProgress(p);assert.equal(rewardPractice(p,id).earned,false);assert.equal(exportProgress(p),snapshot)}
 const saved=parseProgress(exportProgress(p));for(let i=0;i<8;i++)assert.equal(rewardPractice(saved,`tipq:guard:${i}`).earned,false);assert.deepEqual(saved,p);
 const old=loadProgress(null);awardBadge(old,'lesson');awardBadge(old,'tip48:start4');assert.equal(starCount(old),2);assert.equal(rewardPractice(old,'lesson:0').earned,false);assert.equal(rewardPractice(old,'tipq:start4:0').earned,false);assert.deepEqual(parseProgress(exportProgress(old)),old);
});

test('R20 solved notebook entries remain accessible and never regrant a reward after replay or reload',()=>{
 const p=loadProgress(null),board=[0,0,1,0,1,2,0,0,0,2,0,2];
 assert.ok(rememberMistake(p,board,{hole:2}));assert.equal(p.notes.length,1);assert.equal(rewardPractice(p,'note:'+noteKey(board)).earned,true);forgetMistake(p,board);
 assert.equal(p.notes.length,0);assert.deepEqual(p.notesArchive,[{board,hole:2}]);const snapshot=exportProgress(p);assert.equal(rewardPractice(p,'note:'+noteKey(board)).earned,false);assert.equal(exportProgress(p),snapshot);
 const restored=parseProgress(snapshot);assert.ok(rememberMistake(restored,board,{hole:2}));assert.equal(rewardPractice(restored,'note:'+noteKey(board)).earned,false);forgetMistake(restored,board);assert.equal(restored.notesArchive.length,1);assert.equal(starCount(restored),1);assert.equal(restored.growth.petal,1);
});

test('R20 24 counting questions grow in length, cover both goals and wrap, and use the actual sow rule',()=>{
 assert.equal(COUNTING_QUESTIONS.length,24);assert.equal(new Set(COUNTING_QUESTIONS.map(q=>q.id)).size,24);
 let previous=0;const goals=new Set();for(const q of COUNTING_QUESTIONS){validate(q.board);assert.equal(terminal(q.board),null);const n=q.board[q.hole];assert.ok(n>=previous);previous=n;const move=sow(q.board,q.hole);assert.equal(lastLanding(q.board,q.turn,q.hole),move.last);goals.add(move.last)}
 assert.ok(goals.has(6));assert.ok(goals.has(13));assert.ok(COUNTING_QUESTIONS.some(q=>q.board[q.hole]>14));
});

test('R22 catalog order: tab groups, stable price ties within each group, gifts last within group',()=>{
 const kinds=SHOP_KINDS.map(([kind])=>kind);
 assert.deepEqual(sortedShopItems('all').map(x=>x.id),kinds.flatMap(kind=>sortedShopItems(kind).map(x=>x.id)));
 assert.equal(sortedShopItems('all').length,SHOP_ITEMS.length);
 for(const kind of kinds){
  const source=SHOP_ITEMS.filter(x=>x.kind===kind),sorted=sortedShopItems(kind),paid=sorted.filter(x=>!x.gift),gifts=sorted.filter(x=>x.gift);
  assert.equal(sorted.length,source.length);assert.deepEqual(paid.map(x=>x.price),paid.map(x=>x.price).sort((a,b)=>a-b));assert.deepEqual(sorted.slice(paid.length),gifts);
  for(const price of new Set(paid.map(x=>x.price)))assert.deepEqual(paid.filter(x=>x.price===price).map(x=>x.id),source.filter(x=>!x.gift&&x.price===price).map(x=>x.id));
 }
 assert.deepEqual(TIP_IDS,['start4','reply4','trap','guard','goals']);
});

test('R20/R23/R26 unchanged selection outside the intentionally revised losing branch',()=>{
 const source=readFileSync(new URL('../site/kids-coach.mjs',import.meta.url),'utf8'),start=source.indexOf('export async function kidChoose('),split=source.indexOf('  // A certified loss',start),suffix=source.indexOf('  return {move:shallow(p,5),exact:false};',split),end=source.indexOf('\nexport async function hintAdvice(',suffix);
 assert.ok(start>=0&&split>start&&suffix>split&&end>suffix);
 // R25 baseline: all character policies, winning-table choice and offline fallback.
 // Losing-position behavior is separately exercised by test_kids_teacher_resist.mjs.
 assert.equal(createHash('sha256').update(source.slice(start,split)+source.slice(suffix,end)).digest('hex'),'953904dbdd379bf2e9f58ab995f80a15aa638b5106f627b0271c2904f4d4c22c');
});
