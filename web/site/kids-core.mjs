import {flip,sow,terminal,moveKind,validate} from './model.mjs';
// 固定された表示上の位置：下の自分 0..5, 右ゴール6, 上の相手7..12, 左ゴール13。
export const fixedSlot=(slot,turn)=>(slot+7*turn)%14;
// Official numbers are for the fixed visible ring, never the mover-relative game keys.
export const boardNumber=slot=>slot+1;
export const holeNumber=(hole,turn=0)=>boardNumber(fixedSlot(hole,turn));
export const orientNumber=(number,learner)=>holeNumber(number-1,learner===2?1:0);
// Relative paths are persistent identifiers, not display numbers. Replaying the
// short opening gives every historical mover's seat, even with an older JSON.
export function openingPathNumbers(path,learner=null){
 let board=Array(12).fill(4),turn=0;const numbers=[];
 for(const digit of path){const h=Number(digit)-1;numbers.push(holeNumber(h,turn));const m=sow(board,h);board=m.board;if(!m.same)turn=1-turn}
 return numbers.map(n=>orientNumber(n,learner??turn+1));
}
export function fixedRing(board,turn,goals=[0,0]){const p=turn===0?board:flip(board);return [...p.slice(0,6),goals[0],...p.slice(6),goals[1]]}
// 唯一の着手計算 sow の path を再生する。途中の盤をゲームの状態として保存しない。
export function planMove(board,turn,goals,h){
 const move=sow(board,h),ring=fixedRing(board,turn,goals),source=fixedSlot(h,turn);ring[source]=0;
 const lifted=ring.slice(),frames=[];let from=source;
 for(const slot of move.path){const to=fixedSlot(slot,turn);ring[to]++;frames.push({from,to,ring:ring.slice()});from=to}
 const nextGoals=goals.slice();nextGoals[turn]+=move.goals[0];nextGoals[1-turn]+=move.goals[1];
 const nextTurn=move.same?turn:1-turn,kind=moveKind(move),t=terminal(move.board),winner=t===null?null:t===1?nextTurn:1-nextTurn;
 return {move,source,lifted,frames,kind,board:move.board,turn:nextTurn,goals:nextGoals,winner};
}
export function confirmedHints(actions){const wins=actions.filter(a=>a.value===1).map(a=>a.hole);return {wins,unknown:actions.some(a=>a.value!==0&&a.value!==1),hasLoss:actions.some(a=>a.value===0)}}
// R8: same per-stone timing (including the long-move cap) as adultMotionTiming.
// The test imports the adult function; neither production UI imports the other.
export const KID_SPEEDS=Object.freeze(['slow','normal','fast','instant']);
export function kidMotionStep(n,speed){
 if(speed==='instant')return 0;
 const [per,available]=({slow:[390,2980],normal:[195,1490],fast:[100,710]})[speed]||[195,1490];
 return Math.min(per,available/n);
}
export const FREE_AVATARS=Object.freeze(['petal','shell','gem','berry','amber','indigo']);
export const AVATAR_IDS=Object.freeze([...FREE_AVATARS,'lagoon','coral','fern','acorn','dusk','cocoa']);
export const GROWTH_NAMES=Object.freeze(['たね','きらきら','にじの かがやき','はなざかり','ほしの ひかり','もりの たから']);
export const GROWTH_THRESHOLDS=Object.freeze([0,3,8,16,30,50]);
export const FAVORITE_FOOD=Object.freeze(Object.fromEntries(AVATAR_IDS.map((id,i)=>[id,['jellyFood','appleFood','melonFood','peachFood','puddingFood','starFood','melonFood','appleFood','jellyFood','puddingFood','starFood','crownFood'][i]])));
const OLD_AVATARS=Object.freeze({mint:'shell',sun:'gem',lilac:'berry'});
export const BOARD_THEMES=Object.freeze(['wood','sky','garden']);
export const STONE_THEMES=Object.freeze(['candy','jewel','pearl']);
// R16: both per-win prizes and expected rates grow with length (tools/rewards_r16.mjs).
export const WIN_REWARDS=Object.freeze([[1,2,4,12],[3,5,9,13],[5,9,11,40],[7,12,15,56]].map(Object.freeze));
export const CHALLENGE_REWARDS=Object.freeze([[2,3,6,17],[5,7,13,18],[8,13,16,55],[11,17,22,76]].map(Object.freeze));
export function winReward(level,n,challenge=false){const prize=(challenge?CHALLENGE_REWARDS:WIN_REWARDS)[n-1]?.[level];if(!prize)throw Error('invalid reward');return prize}
// One entitlement per cosmetic, actual price paid separately. Old IDs never change.
export const LEGACY_PRICES=Object.freeze({ribbon:2,glasses:3,flower:3,mintCandy:2,berryCandy:3,sunCandy:4});
export const SHOP_ITEMS=Object.freeze([
 {id:'ribbon',kind:'accessory',label:'むらさき リボン',price:6},
 {id:'glasses',kind:'accessory',label:'まるめがね',price:10},
 {id:'flower',kind:'accessory',label:'おはなの ピン',price:12},
 {id:'mintCandy',kind:'set',label:'メロン ソーダ',price:9,stoneTheme:'mintCandy',boardTheme:'melonBoard'},
 {id:'berryCandy',kind:'set',label:'ベリー グミ',price:18,stoneTheme:'berryCandy',boardTheme:'berryBoard'},
 {id:'sunCandy',kind:'set',label:'おひさま ドロップ',price:30,stoneTheme:'sunCandy',boardTheme:'sunBoard'},
 {id:'brooch',kind:'accessory',label:'つきの ブローチ',price:22},
 {id:'tiara',kind:'accessory',label:'ほしの かんむり',price:45},
 {id:'scarf',kind:'clothes',label:'しましま マフラー',price:8},
 {id:'apron',kind:'clothes',label:'おはな エプロン',price:24},
 {id:'cape',kind:'clothes',label:'ほしの マント',price:55},
 {id:'royal',kind:'clothes',label:'もりの たからもの',price:160,requiresTeacher:true},
 {id:'oceanCandy',kind:'set',label:'うみの ほうせき',price:48,stoneTheme:'oceanCandy',boardTheme:'oceanBoard'},
 {id:'moonCandy',kind:'set',label:'つきの しずく',price:100,stoneTheme:'moonCandy',boardTheme:'moonBoard'},
 {id:'auroraCandy',kind:'set',label:'オーロラの たから',price:220,stoneTheme:'auroraCandy',boardTheme:'auroraBoard',requiresTeacher:true},
 {id:'berryFood',kind:'food',label:'もりの ベリー',price:3,points:1},
 {id:'cookieFood',kind:'food',label:'ほしの クッキー',price:8,points:2},
 {id:'cakeFood',kind:'food',label:'にじの ケーキ',price:18,points:4},
 {id:'jellyFood',kind:'food',label:'そらの ゼリー',price:6,points:2},
 {id:'appleFood',kind:'food',label:'りんご',price:7,points:2},
 {id:'melonFood',kind:'food',label:'メロン',price:11,points:3},
 {id:'peachFood',kind:'food',label:'もも',price:12,points:3},
 {id:'puddingFood',kind:'food',label:'プリン',price:22,points:6},
 {id:'starFood',kind:'food',label:'ほしの パフェ',price:40,points:10},
 {id:'crownFood',kind:'food',label:'たからの タルト',price:70,points:16,requires:'tips'},
 {id:'bowBlue',kind:'accessory',label:'そらの リボン',price:18},
 {id:'moonPin',kind:'accessory',label:'おつきさまの ピン',price:65},
 {id:'sunCrown',kind:'accessory',label:'たいようの かんむり',price:180},
 {id:'sailor',kind:'clothes',label:'そらいろ セーラー',price:32},
 {id:'blossom',kind:'clothes',label:'はなの ドレス',price:90},
 {id:'galaxy',kind:'clothes',label:'ほしぞらの ふく',price:360,requires:'tips'},
 {id:'roseCandy',kind:'set',label:'ばらの おかし',price:65,stoneTheme:'roseCandy',boardTheme:'roseBoard'},
 {id:'forestCandy',kind:'set',label:'もりの おくりもの',price:135,stoneTheme:'forestCandy',boardTheme:'forestBoard'},
 {id:'nightCandy',kind:'set',label:'ほしの たからばこ',price:450,stoneTheme:'nightCandy',boardTheme:'nightBoard',requiresTeacher:true},
 {id:'lagoon',kind:'companion',label:'みずの リボン',price:45},
 {id:'coral',kind:'companion',label:'あかい サンゴ',price:120},
 {id:'fern',kind:'companion',label:'もりの シダ',price:240},
 {id:'acorn',kind:'companion',label:'どんぐり',price:0,requires:'teacher',gift:true},
 {id:'dusk',kind:'companion',label:'ゆうぐれ',price:0,requires:'tips',gift:true},
 {id:'cocoa',kind:'companion',label:'ココア',price:0,requires:'quiz',gift:true},
 {id:'meadow',kind:'background',label:'はるの のはら',price:25},
 {id:'sunset',kind:'background',label:'ゆうやけ',price:80},
 {id:'cosmos',kind:'background',label:'ほしの そら',price:600,requiresTeacher:true}
]);
// The tab order is also the group order. Stable ties retain the catalog order.
export const SHOP_KINDS=Object.freeze([['set','たまと ばんの セット'],['accessory','アクセサリー'],['clothes','ふく'],['food','たべもの'],['companion','なかま'],['background','ホームの かざり']]);
export function sortedShopItems(kind='all'){
 const groups=kind==='all'?SHOP_KINDS.map(([id])=>id):[kind];
 return groups.flatMap(id=>SHOP_ITEMS.filter(item=>item.kind===id).sort((a,b)=>Number(!!a.gift)-Number(!!b.gift)||(a.gift?0:a.price-b.price)));
}
const nonnegative=v=>Number.isSafeInteger(v)&&v>=0?v:0;
export const ownedChoices=(p,kind)=>SHOP_ITEMS.filter(x=>p.owned.includes(x.id)).map(x=>['accessory','clothes','background','companion'].includes(kind)?(x.kind===kind?x.id:null):x.kind==='set'?x[kind]:null).filter(Boolean);
export const spendableStars=p=>Math.max(0,starCount(p)-Object.values(p.paid).reduce((n,v)=>n+v,0)-p.foodSpent);
export const TIP_IDS=Object.freeze(['start4','reply4','trap','guard','goals']);
export const quizCount=p=>p.badges.filter(x=>x.startsWith('puzzle:')).length;
export const itemUnlocked=(p,item)=>item.requiresTeacher?!!p.teacherLongWin:item.requires==='teacher'?!!(p.teacherWin||p.teacherLongWin||p.wins[3]):item.requires==='tips'?TIP_IDS.every(id=>p.badges.includes('tip48:'+id)):item.requires==='quiz'?quizCount(p)>=10:true;
export const conditionLabel=item=>item.requiresTeacher?'せんせいに 4こずつで 1かい かつ':item.requires==='teacher'?'せんせいに 1かい かつ':item.requires==='tips'?'こつ カードを 5まい あつめる':item.requires==='quiz'?'クイズを 10もん せいかい':'';
export const availableAvatars=p=>AVATAR_IDS.filter(id=>FREE_AVATARS.includes(id)||SHOP_ITEMS.some(x=>x.kind==='companion'&&x.id===id&&(p.owned.includes(id)||x.gift&&itemUnlocked(p,x))));
export function canBuy(p,item){return !!item&&!item.gift&&itemUnlocked(p,item)&&spendableStars(p)>=item.price&&(item.kind==='food'||!p.owned.includes(item.id))}
export function buyItem(p,id){const item=SHOP_ITEMS.find(x=>x.id===id);if(!canBuy(p,item))return false;if(item.kind==='food'){p.food[id]=(p.food[id]||0)+1;p.foodSpent+=item.price}else{p.paid[id]=item.price;p.owned=SHOP_ITEMS.filter(x=>x.id===id||p.owned.includes(x.id)).map(x=>x.id)}return true}
export const GROWTH_MAX=GROWTH_THRESHOLDS.at(-1);
export const growthStage=points=>GROWTH_THRESHOLDS.reduce((s,t,i)=>points>=t?i:s,0);
// The chosen appearance never lowers earned growth.
export const appearanceStage=(p,id)=>p.growth[id]===GROWTH_MAX&&Number.isInteger(p.appearance?.[id])?p.appearance[id]:growthStage(p.growth[id]);
export function setAppearance(p,id,stage){if(!AVATAR_IDS.includes(id)||p.growth[id]!==GROWTH_MAX||!Number.isInteger(stage)||stage<0||stage>=GROWTH_NAMES.length)return false;p.appearance[id]=stage;return true}
export const teacherUnlocked=p=>p.teacherMet||p.wins[2]>0||p.wins[3]>0||p.teacherWin||p.teacherLongWin;
// Shared by all branches of one match, not by a new match or an opening lesson.
export function roundCredit(){return {claimed:false,growth:0,winMemory:false}}
export function claimRoundWin(credit){if(!credit||credit.claimed)return false;credit.claimed=true;return true}
export function latestWinningTurn(history){for(let i=history.length-1;i>=0;i--)if(history[i].turn===0&&history[i].committed&&history[i].outcome===1)return i;return -1}

const cleanMemory=raw=>({games:nonnegative(raw?.games),wins:nonnegative(raw?.wins),practice:nonnegative(raw?.practice),fed:nonnegative(raw?.fed)});
export function growPet(p,amount,event){const id=p.avatar,before=growthStage(p.growth[id]);if(!Number.isSafeInteger(amount)||amount<0)throw Error('invalid growth');p.growth[id]=Math.min(GROWTH_MAX,p.growth[id]+amount);if(event&&Object.hasOwn(p.memories[id],event))p.memories[id][event]++;const stage=growthStage(p.growth[id]);return {stage,evolved:stage>before,points:p.growth[id]}}
export function foodPoints(avatar,item){return item.points+(FAVORITE_FOOD[avatar]===item.id?1:0)}
export function feedPet(p,id){const item=SHOP_ITEMS.find(x=>x.id===id&&x.kind==='food'),avatar=p.avatar;if(!item||!p.food[id]||p.growth[avatar]>=GROWTH_MAX)return null;p.food[id]--;return growPet(p,foodPoints(avatar,item),'fed')}
const choice=(list,v)=>list.includes(v)?v:list[0];
export const STORAGE_KEY='mancala-kids-r3';
// Device preference, independent of earned records and record transfer.
export const ALWAYS_HINT_KEY='mancala-kids-always-hint-v1';
export function loadAlwaysHint(storage){try{return storage?.getItem(ALWAYS_HINT_KEY)==='true'}catch{return false}}
export function saveAlwaysHint(storage,on){try{storage?.setItem(ALWAYS_HINT_KEY,String(on===true));return !!storage}catch{return false}}
export const NOTE_LIMIT=12;
export function noteKey(board){return board.join(',')}
function countPair(raw){return Array.from({length:2},(_,i)=>Number.isSafeInteger(raw?.[i])&&raw[i]>=0?raw[i]:0)}
function cleanNotes(raw,limit=NOTE_LIMIT){const out=[];for(const x of Array.isArray(raw)?raw:[]){try{const board=validate(x.board);if(terminal(board)!==null||!Number.isInteger(x.hole)||x.hole<0||x.hole>5||!board[x.hole]||out.some(n=>noteKey(n.board)===noteKey(board)))continue;out.push({board,hole:x.hole});if(out.length===limit)break}catch{}}return out}
function syncPracticeFromBadges(p){
 const done=new Set(p.practiceDone);for(const id of p.badges){if(id.startsWith('puzzle:')||id.startsWith('opening4:'))done.add(id);if(id==='lesson')for(let i=0;i<4;i++)done.add(`lesson:${i}`)}
 for(const id of TIP_IDS){const indices=new Set(p.tipProgress[id]);if(p.badges.includes(`tip48:${id}`))for(let i=0;i<8;i++)indices.add(i);for(const index of indices)done.add(`tipq:${id}:${index}`);for(let i=0;i<8;i++)if(done.has(`tipq:${id}:${i}`))indices.add(i);p.tipProgress[id]=[...indices].sort((a,b)=>a-b)}
 for(const note of p.notesArchive)done.add(`note:${noteKey(note.board)}`);p.practiceDone=[...done];
}
export function loadProgress(storage){let raw;try{raw=JSON.parse(storage?.getItem(STORAGE_KEY)||'{}')||{}}catch{raw={}}
 const challengeWins=countPair(raw.challengeWins),challengeGames=countPair(raw.challengeGames).map((n,i)=>Math.max(n,challengeWins[i]));
 const owned=SHOP_ITEMS.filter(x=>x.kind!=='food'&&Array.isArray(raw.owned)&&raw.owned.includes(x.id)).map(x=>x.id);
 const paid=Object.fromEntries(owned.map(id=>[id,Number.isSafeInteger(raw.paid?.[id])&&raw.paid[id]>=0?raw.paid[id]:LEGACY_PRICES[id]??SHOP_ITEMS.find(x=>x.id===id).price]));
 const food=Object.fromEntries(SHOP_ITEMS.filter(x=>x.kind==='food').map(x=>[x.id,nonnegative(raw.food?.[x.id])]));
 const growth=Object.fromEntries(AVATAR_IDS.map(id=>[id,Math.min(GROWTH_MAX,nonnegative(raw.growth?.[id]))]));
 const memories=Object.fromEntries(AVATAR_IDS.map(id=>[id,cleanMemory(raw.memories?.[id])]));
 const appearance=Object.fromEntries(AVATAR_IDS.filter(id=>growth[id]===GROWTH_MAX&&Number.isInteger(raw.appearance?.[id])&&raw.appearance[id]>=0&&raw.appearance[id]<GROWTH_NAMES.length).map(id=>[id,raw.appearance[id]]));
 // Legacy records cannot distinguish which opponent a lost match used. Preserve
 // access for any recorded previous player rather than revoke an earned meeting.
 const teacherMet=raw.teacherMet===true||(!Object.hasOwn(raw,'teacherMet')&&(Object.values(memories).some(m=>m.games>0)||challengeGames.some(n=>n>0)||Array.isArray(raw.wins)&&raw.wins.some(n=>nonnegative(n)>0)))||raw.teacherWin===true||raw.teacherLongWin===true||nonnegative(raw.wins?.[2])>0||nonnegative(raw.wins?.[3])>0;
 const p={owned,paid,food,memories,appearance,teacherMet,teacherWin:raw.teacherWin===true,background:choice(['none',...ownedChoices({owned},'background')],raw.background),foodSpent:nonnegative(raw.foodSpent),growth,bonusStars:nonnegative(raw.bonusStars),teacherLongWin:raw.teacherLongWin===true,clothes:choice(['none',...ownedChoices({owned},'clothes')],raw.clothes),accessory:choice(['none',...ownedChoices({owned},'accessory')],raw.accessory),wins:Array.from({length:4},(_,i)=>nonnegative(raw.wins?.[i])),sideWins:countPair(raw.sideWins),badges:Array.isArray(raw.badges)?[...new Set(raw.badges.filter(x=>typeof x==='string'))]:[],sound:raw.sound!==false,speedVersion:2,speed:KID_SPEEDS.includes(raw.speed)?(raw.speed==='slow'&&raw.speedVersion!==2?'normal':raw.speed):'normal',layout:'side',avatar:choice(AVATAR_IDS,OLD_AVATARS[raw.avatar]||raw.avatar),boardTheme:choice([...BOARD_THEMES,...ownedChoices({owned},'boardTheme')],raw.boardTheme),stoneTheme:choice([...STONE_THEMES,...ownedChoices({owned},'stoneTheme')],raw.stoneTheme),challengeWins,challengeGames,notes:cleanNotes(raw.notes),notesArchive:cleanNotes(raw.notesArchive,Infinity),practiceDone:Array.isArray(raw.practiceDone)?[...new Set(raw.practiceDone.filter(x=>typeof x==='string'))]:[],tipProgress:Object.fromEntries(TIP_IDS.map(id=>[id,Array.isArray(raw.tipProgress?.[id])?[...new Set(raw.tipProgress[id].filter(i=>Number.isInteger(i)&&i>=0&&i<8))]:[]]))};p.avatar=choice(availableAvatars(p),p.avatar);syncPracticeFromBadges(p);return p
}
export function recordChallenge(progress,turn,won,level,n){progress.challengeGames[turn]++;if(!won)return 0;progress.challengeWins[turn]++;if(level>=2)progress.teacherMet=true;const reward=winReward(level,n,true);progress.bonusStars+=reward;if(level===3){progress.teacherWin=true;if(n===4)progress.teacherLongWin=true}return reward}
// Call only with a table-certified proof from an actually committed move.
export function rememberMistake(progress,board,proof){if(!proof)return false;const key=noteKey(board);if(progress.notes.some(x=>noteKey(x.board)===key))return false;progress.notes=cleanNotes([{board,hole:proof.hole},...progress.notes]);return true}
export function forgetMistake(progress,board){const key=noteKey(board),note=progress.notes.find(x=>noteKey(x.board)===key);if(note&&!progress.notesArchive.some(x=>noteKey(x.board)===key))progress.notesArchive.push(note);progress.notes=progress.notes.filter(x=>noteKey(x.board)!==key);syncPracticeFromBadges(progress)}
// Use the same sow path as the real animation, including wrap and both goals.
export function lastLanding(board,turn,hole){return fixedSlot(sow(board,hole).last,turn)}
export function countingOffer(played){return played>=2&&(played-2)%4===0}
export function saveProgress(storage,progress){try{storage?.setItem(STORAGE_KEY,JSON.stringify(progress));return !!storage}catch{return false}}
export function awardBadge(progress,id){if(progress.badges.includes(id))return false;progress.badges.push(id);syncPracticeFromBadges(progress);return true}
export const starCount=p=>p.wins.reduce((a,b)=>a+b,0)+p.badges.length+p.bonusStars;
// Each first correct exercise earns one star and one growth point. Completing a
// lesson/card turns that last bonus star into its sticker; the total stays +1.
export function rewardPractice(p,id){
 syncPracticeFromBadges(p);if(p.practiceDone.includes(id))return {earned:false,stars:0,amount:0,growth:null};
 p.practiceDone.push(id);const before=p.growth[p.avatar],growth=growPet(p,1,'practice');
 if(id.startsWith('puzzle:')||id.startsWith('opening4:'))awardBadge(p,id);else p.bonusStars++;
 const match=/^tipq:([^:]+):([0-7])$/.exec(id);if(match&&TIP_IDS.includes(match[1])){const indices=p.tipProgress[match[1]];if(!indices.includes(Number(match[2])))indices.push(Number(match[2]));indices.sort((a,b)=>a-b);if(indices.length===8&&awardBadge(p,`tip48:${match[1]}`))p.bonusStars--}
 if(id.startsWith('lesson:')&&[0,1,2,3].every(i=>p.practiceDone.includes(`lesson:${i}`))&&awardBadge(p,'lesson'))p.bonusStars--;
 return {earned:true,stars:1,amount:growth.points-before,growth};
}
// Fixed, reproducible counting exercises ordered by the number picked up.
export const COUNTING_QUESTIONS=Object.freeze([[5,1],[4,1],[4,2],[2,2],[3,3],[1,3],[2,4],[0,4],[1,5],[5,5],[0,6],[4,6],[5,7],[3,7],[4,8],[2,8],[3,9],[1,10],[2,11],[0,12],[0,13],[5,14],[2,16],[4,20]].map(([hole,n],i)=>{const board=Array(12).fill(0);board[hole]=n;board[(hole+1)%6]=1;board[6+i%6]=1;return Object.freeze({id:`c${String(i+1).padStart(2,'0')}`,board:Object.freeze(board),hole,turn:0})}));

export const RECORD_FORMAT='mancala-kids-record';
export const RECORD_VERSION=3;
// File and pasted-text imports use this same validator. Loading local older
// state remains tolerant; an explicitly imported broken record is never reset.
function validateProgressRecord(raw,version){
 const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
 const number=x=>Number.isSafeInteger(x)&&x>=0;
 const fail=()=>{throw Error('きろくの なかみが こわれているよ。いまの きろくは かわらないよ。')};
 if(!object(raw))fail();const known=Object.keys(loadProgress(null));
 if(Object.keys(raw).some(k=>!known.includes(k)))fail();
 if((version===3?known:version===2?known.filter(k=>!['appearance','teacherMet'].includes(k)):['wins','badges','avatar']).some(k=>!Object.hasOwn(raw,k)))fail();
 const has=k=>Object.hasOwn(raw,k);
 const array=(key,test,length=null)=>{if(!has(key))return;const a=raw[key];if(!Array.isArray(a)||(length!==null&&a.length!==length)||a.some(x=>!test(x)))fail()};
 const strings=key=>{array(key,x=>typeof x==='string'&&x.length>0);if(has(key)&&new Set(raw[key]).size!==raw[key].length)fail()};
 for(const [key,length] of [['wins',4],['sideWins',2],['challengeWins',2],['challengeGames',2]])array(key,number,length);
 for(const key of ['foodSpent','bonusStars'])if(has(key)&&!number(raw[key]))fail();
 for(const key of ['sound','teacherWin','teacherLongWin','teacherMet'])if(has(key)&&typeof raw[key]!=='boolean')fail();
 for(const key of ['badges','owned','practiceDone'])strings(key);
 const eligible=SHOP_ITEMS.filter(x=>x.kind!=='food').map(x=>x.id);
 if(has('owned')&&raw.owned.some(id=>!eligible.includes(id)))fail();
 const mapNumbers=(key,ids,max=Number.MAX_SAFE_INTEGER)=>{if(!has(key))return;const value=raw[key];if(!object(value)||Object.entries(value).some(([id,n])=>!ids.includes(id)||!number(n)||n>max))fail()};
 mapNumbers('paid',raw.owned||[]);mapNumbers('food',SHOP_ITEMS.filter(x=>x.kind==='food').map(x=>x.id));mapNumbers('growth',AVATAR_IDS,GROWTH_MAX);mapNumbers('appearance',AVATAR_IDS,GROWTH_NAMES.length-1);if(has('appearance')&&Object.keys(raw.appearance).some(id=>raw.growth?.[id]!==GROWTH_MAX))fail();
 if(has('memories')){if(!object(raw.memories))fail();for(const [id,m] of Object.entries(raw.memories)){if(!AVATAR_IDS.includes(id)||!object(m)||Object.entries(m).some(([k,n])=>!['games','wins','practice','fed'].includes(k)||!number(n)))fail()}}
 for(const key of ['notes','notesArchive'])if(has(key)){const a=raw[key];if(!Array.isArray(a))fail();for(const note of a){if(!object(note)||Object.keys(note).some(k=>!['board','hole'].includes(k)))fail();try{validate(note.board)}catch{fail()}if(terminal(note.board)!==null||!Number.isInteger(note.hole)||note.hole<0||note.hole>5||!note.board[note.hole])fail()}if(cleanNotes(a,key==='notes'?NOTE_LIMIT:Infinity).length!==a.length)fail()}
 if(has('tipProgress')){if(!object(raw.tipProgress))fail();for(const [id,indices] of Object.entries(raw.tipProgress)){if(!TIP_IDS.includes(id)||!Array.isArray(indices)||indices.some(i=>!Number.isInteger(i)||i<0||i>7)||new Set(indices).size!==indices.length)fail()}}
 const choices={avatar:[...AVATAR_IDS,...Object.keys(OLD_AVATARS)],speed:KID_SPEEDS,layout:version===1?['side','stacked']:['side'],background:['none',...SHOP_ITEMS.filter(x=>x.kind==='background').map(x=>x.id)],clothes:['none',...SHOP_ITEMS.filter(x=>x.kind==='clothes').map(x=>x.id)],accessory:['none',...SHOP_ITEMS.filter(x=>x.kind==='accessory').map(x=>x.id)],boardTheme:[...BOARD_THEMES,...SHOP_ITEMS.filter(x=>x.kind==='set').map(x=>x.boardTheme)],stoneTheme:[...STONE_THEMES,...SHOP_ITEMS.filter(x=>x.kind==='set').map(x=>x.stoneTheme)]};
 for(const [key,values] of Object.entries(choices))if(has(key)&&!values.includes(raw[key]))fail();
 if(has('speedVersion')&&![1,2].includes(raw.speedVersion))fail();
 const p=loadProgress({getItem:()=>JSON.stringify(raw)});
 if(has('challengeWins')&&has('challengeGames')&&raw.challengeWins.some((n,i)=>n>raw.challengeGames[i]))fail();
 if(!availableAvatars(p).includes(OLD_AVATARS[raw.avatar]||raw.avatar))fail();
 for(const key of ['clothes','accessory','background','boardTheme','stoneTheme'])if(has(key)&&p[key]!==raw[key])fail();
 // All keys in current dictionaries are required in current exports. Legacy
// v1 allows sparse dictionaries, so old food/avatars receive zero defaults.
 if(version>=2){for(const key of ['paid','food','growth','memories','tipProgress']){if(Object.keys(raw[key]).length!==Object.keys(p[key]).length)fail()}for(const m of Object.values(raw.memories))if(Object.keys(m).length!==4)fail()}
 return p;
}
export function exportProgress(progress){validateProgressRecord(progress,RECORD_VERSION);return JSON.stringify({format:RECORD_FORMAT,version:RECORD_VERSION,progress},null,2)}
export function parseProgress(text){
 let envelope;try{envelope=JSON.parse(text)}catch{throw Error('きろくを よめないよ。ファイルや もじを たしかめてね。')}
 if(!envelope||envelope.format!==RECORD_FORMAT||!Object.hasOwn(envelope,'progress'))throw Error('マンカラの もりの きろくでは ないよ。');
 if(![1,2,RECORD_VERSION].includes(envelope.version))throw Error('この きろくの ばんは まだ よめないよ。');
 return validateProgressRecord(envelope.progress,envelope.version);
}
export const LESSONS=[
 {board:[0,2,0,0,1,0,1,0,0,0,0,0],hole:1,title:'1. たまを くばろう',instruction:'ひかっている ところを おしてね。',success:'2つの たまを 1つずつ くばれたね！'},
 {board:[1,0,0,0,2,0,1,0,0,0,0,0],hole:4,title:'2. ゴールを めざそう',instruction:'さいごの たまは どこに はいるかな？ どちらの ゴールかな？',success:'ゴールに はいった！ もういっかい できるよ。'},
 {board:[13,0,0,0,1,0,1,0,0,0,0,0],hole:0,title:'3. ぐるっと まわろう',instruction:'13こ あるよ。 あいての ゴールにも はいるかな？',success:'あいての ゴールでも もういっかい！'},
 {board:[0,0,0,0,0,1,1,0,0,0,0,0],hole:5,title:'4. ぜんぶ なくそう',instruction:'じぶんの たまが ぜんぶ なくなると…？',success:'やった！ じぶんの たまが 0こに なったら かち！'}
];

// The old wins+badges formula is the migration baseline; only new bonuses are added.
export function recordWin(progress,level,turn,n){const reward=winReward(level,n);progress.wins[level]++;if(level>=2)progress.teacherMet=true;progress.sideWins[turn]++;progress.bonusStars+=reward-1;if(level===3){progress.teacherWin=true;if(n===4)progress.teacherLongWin=true}return reward}

// R25: the current round lives only in the tab, separate from exported progress.
// Save stable positions and the credit already used by an undo/replay. Old saves
// have no such key and simply open the home screen.
export const ROUND_KEY='mancala-kids-round-v1';
export function clearRound(storage){try{storage?.removeItem(ROUND_KEY)}catch{}}
export function saveRound(storage,round){try{storage?.setItem(ROUND_KEY,JSON.stringify({version:1,...round}));return !!storage}catch{clearRound(storage);return false}}
export function loadRound(storage){
 try{
  const r=JSON.parse(storage?.getItem(ROUND_KEY)||'null');if(!r)return null;
  const o=r.options,turn=t=>t===0||t===1;
  if(r.version!==1||!Number.isInteger(r.level)||r.level<0||r.level>3||![1,2,3,4].includes(r.n)||!o||!turn(o.turn)||!['first','second','random'].includes(o.source)||typeof o.friend!=='boolean'||typeof o.challenge!=='boolean'||o.friend&&o.challenge)throw Error('round');
  if(o.friend&&(!Array.isArray(o.friendAvatars)||o.friendAvatars.length!==2||!o.friendAvatars.every(x=>AVATAR_IDS.includes(x))))throw Error('avatars');
  const validPos=p=>!!p&&turn(p.turn)&&Array.isArray(p.goals)&&p.goals.length===2&&p.goals.every(x=>Number.isInteger(x)&&x>=0&&x<=48)&&validate(p.board).reduce((a,b)=>a+b,0)+p.goals[0]+p.goals[1]<=48&&terminal(p.board)===null;
  if(!validPos(r.position)||o.snapshot&&!validPos(o.snapshot)||!Array.isArray(r.history))throw Error('position');
  const same=(a,b)=>a.turn===b.turn&&a.board.every((x,i)=>x===b.board[i])&&a.goals.every((x,i)=>x===b.goals[i]);
  let pos=o.snapshot||{board:Array(12).fill(r.n),turn:o.turn,goals:[0,0]};
  for(const e of r.history){if(!validPos(e)||!same(pos,e)||!e.committed||!Number.isInteger(e.hole)||e.hole<0||e.hole>5||!e.board[e.hole])throw Error('history');pos=planMove(e.board,e.turn,e.goals,e.hole);if(pos.kind==='end'||pos.kind!==e.kind)throw Error('move')}
  if(!same(pos,r.position))throw Error('continuity');
  const c=r.credit;if(c===null?!o.snapshot:!c||typeof c.claimed!=='boolean'||typeof c.winMemory!=='boolean'||!Number.isInteger(c.growth)||c.growth<0||c.growth>3)throw Error('credit');
  return r;
 }catch{clearRound(storage);return null}
}
// A known opening fact describes the mover-relative all-n board, not a
// heuristic for any later position. A confirmed conflict must stay unknown.
export function documentedOpeningOutcome(board,n,side){
 return board.length===12&&board.every(x=>x===n)&&side?.reason!=='conflict'&&(side?.turn===0||side?.turn===1)?(side.turn===0?1:0):null;
}
export function bundledTableDescription({EARLY_BASE,EARLY_MIN,FALLBACK_MAX,FALLBACK_SPARSE_MIN}){
 const parts=[];
 if(FALLBACK_MAX>0)parts.push(`盤上の玉が${FALLBACK_MAX}個以下の全局面`);
 if(FALLBACK_SPARSE_MIN<=48)parts.push(`${FALLBACK_SPARSE_MIN}〜48個で、はじめの盤から実際に現れる局面`);
 if(EARLY_BASE&&EARLY_MIN<=48)parts.push(`${EARLY_MIN}〜48個の序盤の表にある局面`);
 return parts.length?`サイト内の表は${parts.join('、')}に使います。`:'サイト内の勝敗表は設定されていません。';
}
