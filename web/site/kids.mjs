import {terminal,moves} from './model.mjs';
import {Table} from './data.mjs';
import {chooseMove,shallow,advancedFallback,rankWinningHints,rankMatchHints,WIN_HINT_LIMITS} from './ai.mjs';
import {DATA_BASE,FALLBACK_BASE,FALLBACK_MAX,FALLBACK_SPARSE_MIN,EARLY_BASE,EARLY_MIN,GITHUB_URL,ARTICLE_URL} from './config.mjs';
import {fixedRing,fixedSlot,boardNumber,holeNumber,openingPathNumbers,SHOP_KINDS,planMove,confirmedHints,loadProgress,saveProgress,awardBadge,starCount,LESSONS,recordWin,recordChallenge,rememberMistake,forgetMistake,lastLanding,kidMotionStep,AVATAR_IDS,BOARD_THEMES,STONE_THEMES,SHOP_ITEMS,ownedChoices,spendableStars,buyItem,winReward,canBuy,itemUnlocked,feedPet,growthStage,GROWTH_MAX,GROWTH_NAMES,GROWTH_THRESHOLDS,FAVORITE_FOOD,FREE_AVATARS,availableAvatars,conditionLabel,growPet,foodPoints,exportProgress,parseProgress,rewardPractice,COUNTING_QUESTIONS,sortedShopItems,appearanceStage,setAppearance,teacherUnlocked,roundCredit,claimRoundWin,latestWinningTurn,loadRound,saveRound,clearRound,documentedOpeningOutcome,bundledTableDescription,loadAlwaysHint,saveAlwaysHint} from './kids-core.mjs';
import {openingSide,openingTwoProof,kidActions,kidChoose,hintAdvice,reviewEvidence,dayKey,dailyIndex,TIPS,tipQuestion,stonesLeft,chooseStartSide,openingMessage,positionOutcome,chanceHoles,moveComment,ruleRecap,notebookEvidence,reviewContinuation,openingLessonNode,openingLessonNext,exactRuleCue,tipCertifiedReply,OPENING_FACTS,teacherWarning,ruleHint} from './kids-coach.mjs';
import {KID_CAST,KID_GUIDE,KID_ME,KID_AVATARS,seedSVG,stickerSVG,foodSVG} from './kids-art.mjs';
const table=new Table(DATA_BASE,{fallbackBase:FALLBACK_BASE,fallbackMax:FALLBACK_MAX,prefetchActions:false});
const smallTable=new Table(FALLBACK_BASE);
const root=document.querySelector('#kids'),stars=document.querySelector('#stars'),spendable=document.querySelector('#spendable-stars'),soundButton=document.querySelector('#sound');
let storage,roundStorage;try{storage=window.localStorage}catch{}try{roundStorage=window.sessionStorage}catch{}
let alwaysHint=loadAlwaysHint(storage);
const progress=loadProgress(storage),reduceMotion=matchMedia('(prefers-reduced-motion: reduce)');
let epoch=0,screen='',selected=0,size=2,sideChoice='first',audio=null,audioGain=null,puzzleList=null,puzzleIndex=0;
// A confirmed contradiction is retained for this page; do not redisplay an already rejected fact.
const openingChecks=new Map(),openingPending=new Map();
const initialOpening=n=>openingChecks.get(n)||{turn:OPENING_FACTS[n]===1?0:1,reason:'documented'};
function checkOpening(n){if(openingChecks.has(n))return Promise.resolve(openingChecks.get(n));if(!openingPending.has(n)){const p=openingSide(n,table).then(side=>{if(side.reason==='table'||side.reason==='conflict')openingChecks.set(n,side);return side}).finally(()=>openingPending.delete(n));openingPending.set(n,p)}return openingPending.get(n)}
const opponents=KID_CAST;
const metTeacher=()=>teacherUnlocked(progress);
const secretName=()=>metTeacher()?opponents[3].name:'かくれた ともだち';
function secretArt(){const art=el('span','secret-friend');art.textContent='？';art.setAttribute('aria-hidden','true');return art}
function publicCondition(item){return conditionLabel(item).replace('せんせい',metTeacher()?'せんせい':'かくれた ともだち')}
function announceTeacher(node,wasMet){if(!wasMet&&metTeacher()){const art=mascot(opponents[3]);art.classList.add('sticker-art');const wrap=add(el('div','sticker-reward teacher-unlocked'),art,add(el('div'),el('strong','','あたらしい ともだちに あえた！'),el('p','',opponents[3].name)));wrap.setAttribute('role','status');node.parentElement.append(wrap)}}
const me=(look=progress)=>({...KID_AVATARS[look.avatar]||KID_ME,accessory:look.accessory,clothes:look.clothes,stage:appearanceStage(progress,look.avatar)});
function applyLook(look=progress){root.dataset.boardTheme=look.boardTheme;root.dataset.stoneTheme=look.stoneTheme;root.dataset.homeBackground=look.background||'none'}
applyLook();
function el(tag,cls='',text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n}
function add(n,...children){n.append(...children);return n}
function button(label,fn,cls=''){const b=el('button',cls,label);b.type='button';b.addEventListener('click',()=>{primeAudio(true);fn()});return b}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const active=t=>t===epoch;
function enter(name){if(name!=='game')clearRound(roundStorage);epoch++;screen=name;document.body.scrollTop=0;document.documentElement.classList.remove('selection-active','teacher-warning-active');root.dataset.screen=name;root.replaceChildren();applyLook();window.scrollTo(0,0);return epoch}
// Selection screens share one permanent action area, outside the scroll viewport.
function selectionAction(action){const band=add(el('div','selection-action'),action);root.append(band);document.documentElement.classList.add('selection-active');document.body.scrollTop=0;window.scrollTo(0,0);return band}
function updateStars(){const total=starCount(progress),available=spendableStars(progress);stars.textContent=`★ ${total}`;stars.setAttribute('aria-label',`あつめた ほし ${total}こ`);spendable.textContent=`★ ${available}`;spendable.setAttribute('aria-label',`つかえる ほし ${available}こ`);soundButton.textContent=`おと ${progress.sound?'あり':'なし'}`;soundButton.setAttribute('aria-pressed',String(progress.sound))}
function persist(){saveProgress(storage,progress);updateStars()}
function primeAudio(tap=false){if(!progress.sound)return;try{const C=window.AudioContext||window.webkitAudioContext;if(!C)return;if(!audio){audio=new C();audioGain=audio.createGain();audioGain.connect(audio.destination)}audioGain.gain.value=1;if(audio.state!=='running')audio.resume().then(()=>{if(tap)tone([510],.045)}).catch(()=>{});else if(tap)tone([510],.045)}catch{}}
function tone(notes=[620],duration=.085){if(!progress.sound||!audio||audio.state!=='running')return;try{notes.forEach((f,i)=>{const o=audio.createOscillator(),g=audio.createGain(),t=audio.currentTime+i*duration*1.15;o.type='sine';o.frequency.value=f;g.gain.setValueAtTime(.0001,t);g.gain.exponentialRampToValueAtTime(.075,t+.012);g.gain.exponentialRampToValueAtTime(.0001,t+duration);o.connect(g);g.connect(audioGain);o.start(t);o.stop(t+duration+.01)})}catch{}}
soundButton.onclick=()=>{progress.sound=!progress.sound;persist();if(audioGain)audioGain.gain.value=progress.sound?1:0;primeAudio(true)};updateStars();
// Original, local SVG. Keep all feedback in one guide, never use an image service.
function mascot(c,hero=false,mood='happy'){const w=el('div',hero?'hero-art':'mascot');w.dataset.mood=mood;w.innerHTML=seedSVG(c,mood);return w}
function setMood(w,c,mood){if(w.dataset.mood!==mood){w.dataset.mood=mood;w.innerHTML=seedSVG(c,mood)}}
function growthFeedback(target,r,amount){if(!target||!r)return;const parent=target.parentElement;if(!parent)return;parent.querySelector('.growth-reward')?.remove();const notice=add(el('div',`growth-reward${r.evolved?' evolved':''}`),mascot(me(),false,'joy'),el('span','',r.evolved?`しんかしたよ！ ${GROWTH_NAMES[r.stage]}`:amount?`いっしょに がんばったね！ そだつ ちから +${amount}`:'いっしょに がんばったね！'));notice.setAttribute('role','status');target.after(notice);if(r.evolved)tone([523,659,784,1047],.11)}
function earnPractice(id,target){const r=rewardPractice(progress,id);if(r.earned){growthFeedback(target,r.growth,r.amount);persist()}return r.earned}
function back(fn=home,label='‹ もどる'){return button(label,fn,'back')}
function heading(title,fn=home){return add(el('div','screen-heading'),el('h1','',title),back(fn))}
function homeCard(icon,title,sub,fn,primary=false){const art=icon instanceof Element?icon:typeof icon==='object'?mascot(icon,false,'cheer'):el('span','card-icon',icon);art.setAttribute('aria-hidden','true');return add(button('',fn,`home-card${primary?' primary':''}`),art,add(el('span'),el('strong','',title),el('span','sub',sub)))}
function collectionArt(){const x=el('span','collection-icon');x.append(mascot(friendLook('amber')),mascot(friendLook('indigo')));return x}
function home(){
 enter('home');const self=add(button('',()=>friendship(progress.avatar,home),'home-self'),mascot(me(),true,'cheer'),el('span','self-caption',`じぶん：${KID_AVATARS[progress.avatar].label}`));self.setAttribute('aria-label',`${KID_AVATARS[progress.avatar].label}の なかよしを みる`);self.title='なかよしを みる';
 const hero=add(el('section','home-hero'),add(el('div','hero-copy'),el('div','eyebrow','たまを くばって あそぼう'),el('h1','','マンカラの もり\nようこそ！'),el('p','','あそんで つよく なろう！')),self);
 root.append(hero,add(el('section','home-options'),homeCard(opponents[0],'すぐ あそぶ！','まめと 1こずつ・じぶんから',quickPlay,true),homeCard(opponents[2],'じぶんで えらぶ','ともだち・たまの かず・ばん',()=>setup()),homeCard(KID_GUIDE,'れんしゅう','あそびかた・クイズ',practiceMenu),homeCard(metTeacher()?opponents[3]:homeIllustration('daily'),'ヒントなしで ちょうせん','じぶんの ちからで！',()=>setup(false,true))),add(el('section','home-extras'),homeCard(homeIllustration('book'),'シールちょう','こつを あつめよう',stickerBook),homeCard(me(),'きせかえ','じぶん・ばん・たま',dressUp),homeCard(collectionArt(),'なかま・ずかん','そだてる・あつめる',collection),homeCard(homeIllustration('shop'),'ショップ','ほしで かおう',shop)));
}
function quickPlay(returnTo=home){selected=0;size=1;sideChoice='first';startGame(0,1,{turn:0,source:'first',quick:true,returnTo,selectOpponent:()=>setup(false,false,returnTo)})}
const TEACHER_COPY='せんせいは ぜんぶの こたえを しっているよ。 かてる てを のがさないよ。 まけそうな ときも、ねばるよ。';
const TEACHER_OFFLINE='いまは こたえを よめないよ。 せんせいは さきを かんがえて うつので、まちがえる ことも あるよ。';
async function teacherReady(board){try{return positionOutcome(board,await table.actions(board))!==null}catch{return false}}
let friendAvatars=null;
function friendLook(id){return {...KID_AVATARS[id],accessory:progress.accessory,clothes:progress.clothes,stage:appearanceStage(progress,id)}}
function setup(friend=false,challenge=false,returnTo=home,singleOrigin=returnTo){
 const token=enter('setup');let check=0;if(selected===3&&!metTeacher())selected=2;
 if(!friendAvatars)friendAvatars=[progress.avatar,availableAvatars(progress).find(id=>id!==progress.avatar)||progress.avatar];
 friendAvatars=friendAvatars.map(id=>availableAvatars(progress).includes(id)?id:progress.avatar);
 const warning=el('p','teacher-warning');warning.setAttribute('role','status');warning.hidden=true;
 root.append(heading(challenge?'ヒントなしで ちょうせん':friend?'ふたりで あそぶ':'だれと あそぶ？',returnTo));
 if(challenge)root.append(el('p','lesson-copy','ヒントも もどすことも なし。 じぶんの ちからで ためそう！ おわったら ふりかえろう。'));
 const list=el('div','choices'),sizes=el('div','size-row'),sides=el('div','side-row'),note=el('p','setup-note'),teacherNote=el('p','teacher-setup-note'),start=button('はじめる！',begin,'primary-action start');
 const chooseButtons=opponents.map((o,i)=>{const locked=i===3&&!metTeacher(),b=button('',()=>{if(!locked){selected=i;update()}},'choice');b.dataset.opponent=i;b.disabled=locked;add(b,locked?secretArt():mascot(o),el('strong','',locked?secretName():o.name),el('small','',locked?'こはくに かつと あえるよ':`${i+1}・${o.desc}`),el('span','choice-wins',locked?'':`かった ${progress.wins[i]}かい`),el('span','choice-reward'));list.append(b);return b});
 const sizeButtons=[1,2,3,4].map(n=>{const b=button(n===1?'おためし・1こ':n===2?'みじかい・2こ':n===3?'ふつう・3こ':'ながい・4こ',()=>{size=n;update()},'size-choice');b.dataset.size=n;sizes.append(b);return b});
 sides.setAttribute('role','group');sides.setAttribute('aria-label','どっちから はじめる？');
 const choices=[['first','じぶんから','さきの ばん'],['second','あいてから','あとの ばん'],['random','じゃんけん','くじで きめる']];
 const sideButtons=choices.map(([v,label,sub])=>{const b=button('',()=>{sideChoice=v;update()},'side-choice');b.dataset.startSide=v;add(b,el('strong','',label),el('small','',sub));sides.append(b);return b});
 function prizes(side){chooseButtons.forEach((b,i)=>{b.setAttribute('aria-pressed',String(i===selected));const r=b.querySelector('.choice-reward'),hide=b.disabled||i===3&&(sideChoice==='random'||side?.turn!==null&&(sideChoice==='second'?1:0)!==side?.turn);r.hidden=hide;r.textContent=hide?'':`かつと ★ ${winReward(i,size,challenge)}こ`})}
 function update(){
  const rev=++check;teacherNote.hidden=friend||selected!==3;teacherNote.textContent=selected===3?'せんせいの こたえを よんでいるよ…':'';
  sizeButtons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i+1===size)));sideButtons.forEach((b,i)=>b.setAttribute('aria-pressed',String(choices[i][0]===sideChoice)));
  note.textContent=friend?'さきの ばんは した、あとの ばんは うえで あそぶよ。':sideChoice==='random'?'どっちが さきか、くじで きめるよ！':sideChoice==='second'?'あいてから。 きみは あとの ばん！':'きみから はじめるよ！';
  const renderWarning=(side,ready=true)=>{prizes(side);const text=(!friend&&selected===3)?teacherWarning(side,sideChoice,ready):'';warning.textContent=text;warning.hidden=!text;document.documentElement.classList.toggle('teacher-warning-active',!!text)};
  renderWarning(initialOpening(size));
  if(!friend&&table.autoPrefetch)table.schedulePrepare(Array(12).fill(size));
  if(!friend&&selected===3)void Promise.all([checkOpening(size),teacherReady(Array(12).fill(size))]).then(([side,ready])=>{if(active(token)&&check===rev){teacherNote.textContent=ready?TEACHER_COPY:TEACHER_OFFLINE;teacherNote.dataset.mode=ready?'exact':'approximate';renderWarning(side,ready)}}).catch(()=>{});
 }
 function begin(){const turn=friend?0:chooseStartSide(sideChoice),reopen=()=>setup(friend,challenge,returnTo,singleOrigin);startGame(selected,size,{friend,friendAvatars:friend?friendAvatars.slice():undefined,challenge,turn,source:friend?'first':sideChoice,returnTo:reopen,selectOpponent:reopen})}
 const panel=el('section','setup');
 if(!friend)panel.append(el('h2','','ともだちを えらぼう'),list,teacherNote);
 else{for(const [seat,label] of [[0,'さきの ばん・した'],[1,'あとの ばん・うえ']]){const row=el('div','friend-choices');row.setAttribute('role','group');row.setAttribute('aria-label',label);panel.append(el('h2','',label),row);for(const id of availableAvatars(progress)){const b=button('',()=>{friendAvatars[seat]=id;row.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.avatar===id)))},'dress-choice');b.dataset.friendSeat=seat;b.dataset.avatar=id;b.setAttribute('aria-pressed',String(friendAvatars[seat]===id));add(b,mascot(friendLook(id)),el('strong','',KID_AVATARS[id].label));row.append(b)}}}
 panel.append(el('h2','','たまの かず'),sizes);if(!friend)panel.append(el('h2','','どっちから はじめる？'),sides);panel.append(note);
 if(!friend&&!challenge)panel.append(button('ふたりで あそぶ',()=>setup(true,false,()=>setup(false,false,returnTo),returnTo),'secondary-start'));else if(friend)panel.append(button('ひとりで あそぶ',()=>setup(false,false,singleOrigin),'secondary-start'));
 root.append(panel);update();selectionAction(add(el('div','setup-decision'),warning,start));
}
function player(c,name){const chip=el('span','turn-chip'),art=mascot(c);const node=add(el('div','player'),art,el('span','who',name),chip);return {node,set(on,label){node.classList.toggle('active',on);chip.textContent=label||(on?'いまの ばん':'まっているよ')},mood(value){setMood(art,c,value)},refresh(next){c=next;art.innerHTML=seedSVG(c,art.dataset.mood)}}}
function makeBoard(onHole,friend=false){const wrap=el('div','board-wrap'),board=el('div','kid-board');wrap.dataset.layout='side';board.setAttribute('aria-label','マンカラの ばん');const cells=[];
 for(let s=0;s<14;s++){const goal=s===6||s===13;const node=goal?el('div','kid-pit goal'):button('',()=>onHole(s),'kid-pit');node.dataset.slot=s;const count=el('span','count'),marbles=el('span','marbles');marbles.setAttribute('aria-hidden','true');if(goal){node.addEventListener('click',()=>{if(node.dataset.guess==='true'){primeAudio(true);onHole(s)}});node.addEventListener('keydown',e=>{if(node.dataset.guess==='true'&&['Enter',' '].includes(e.key)){e.preventDefault();onHole(s)}})}if(goal)node.append(add(el('span','goal-label'),el('span','goal-owner',friend?(s===6?'したの':'うえの'):(s===6?'じぶんの':'あいての')),document.createTextNode(' '),el('span','goal-word','ゴール')));{const number=el('span','pit-number',String(boardNumber(s)));number.setAttribute('aria-hidden','true');node.prepend(number)}node.append(marbles,count);node.style.setProperty('--col',String(s===6?8:s===13?1:s<6?s+2:14-s));node.style.setProperty('--row',goal?'1 / 3':s<6?'2':'1');node.style.setProperty('--mobile-col',s===6?'4 / 7':s===13?'1 / 4':String(s<6?s+1:13-s));node.style.setProperty('--mobile-row',String(s===6?4:s===13?1:s<6?3:2));cells.push({node,count,marbles,value:-1});board.append(node)}wrap.append(board);
 function render(ring,{enabled=[],marks=[],recommended=[],last=-1,source=-1,inspect=false,guess=false,touchGoals=false}={}){for(let s=0;s<14;s++){const c=cells[s],v=ring[s];if(c.value!==v){c.value=v;c.count.textContent=String(v);c.node.classList.toggle('many',v>4);const cap=s===6||s===13?3:12;c.marbles.replaceChildren(...Array.from({length:Math.min(v,cap)},()=>el('span','marble')));if(s!==6&&s!==13&&v>cap)c.marbles.append(el('span','marble-more',`+${v-cap}`));if(s===6||s===13)c.node.setAttribute('aria-label',`${friend?(s===6?'した':'うえ'):(s===6?'じぶん':'あいて')}の ${boardNumber(s)}ばんの ゴール ${v}こ`)}const on=enabled.includes(s),mark=marks.includes(s),best=mark&&recommended.includes(s);c.node.classList.toggle('recommended',best);if(c.node.tagName==='BUTTON'){c.node.disabled=!on&&!inspect&&!guess;c.node.setAttribute('aria-label',`${friend?(s<6?'した':'うえ'):(s<6?'じぶん':'あいて')}の ${boardNumber(s)}ばん、たま ${v}こ${mark?'、ひかっている':''}${best?'、おすすめ':''}`)}if(s===6||s===13){c.node.dataset.guess=String(guess||touchGoals);if(guess||touchGoals){c.node.tabIndex=0;c.node.setAttribute('role','button')}else{c.node.removeAttribute('tabindex');c.node.removeAttribute('role')}}c.node.classList.toggle('guess-target',guess);c.node.classList.toggle('playable',on);c.node.classList.toggle('marked',mark);c.node.classList.toggle('last',s===last);c.node.classList.toggle('source',s===source&&s!==last)}}
 async function animate(plan,valid){render(plan.lifted);for(const f of plan.frames){if(!valid())return false;const delay=reduceMotion.matches?0:kidMotionStep(plan.frames.length,progress.speed);if(!delay){render(plan.frames.at(-1).ring,{last:plan.frames.at(-1).to});return true}const a=cells[f.from].node.getBoundingClientRect(),b=cells[f.to].node.getBoundingClientRect(),r=wrap.getBoundingClientRect(),dot=el('span','flying');dot.style.left=`${a.left+a.width/2-r.left+wrap.scrollLeft-11}px`;dot.style.top=`${a.top+a.height/2-r.top-11}px`;wrap.append(dot);let motion;try{motion=dot.animate([{transform:'translate(0,0) scale(1)'},{transform:`translate(${(b.left+b.width/2-a.left-a.width/2)/2}px,${(b.top+b.height/2-a.top-a.height/2)/2-18}px) scale(1.12)`},{transform:`translate(${b.left+b.width/2-a.left-a.width/2}px,${b.top+b.height/2-a.top-a.height/2}px) scale(1)`}],{duration:delay,easing:'ease-in-out',fill:'forwards'})}catch{}await wait(delay);motion?.cancel();dot.remove();if(!valid())return false;render(f.ring,{last:f.to});tone([f.to===6||f.to===13?880:430+30*(f.to%7)],.055);}return true}
 return {node:wrap,render,animate}}
const recommendedHoles=ranks=>ranks?.filter(r=>r.rank===1).map(r=>r.hole)??[];
const recommendedCopy=holes=>holes.length>1?' ★の ては おなじくらい おすすめ。':' ★は いちばん おすすめ。';
const certifiedHintActions=(board,wins)=>moves(board).map(m=>({...m,value:wins.includes(m.hole)?1:0}));
function message(){const guide=mascot(KID_GUIDE,false,'cheer'),copy=el('span'),node=add(el('div','game-message'),guide,copy);node.setAttribute('role','status');return {node,set(t,celebrate=false,mood=celebrate?'joy':'cheer'){copy.textContent=t;node.classList.toggle('celebrate',celebrate);setMood(guide,KID_GUIDE,mood)}}}
function speedControl(){const box=add(el('div','speed-label'),el('span','','たまの はやさ：')),row=el('div','speed-buttons');row.setAttribute('role','group');row.setAttribute('aria-label','たまの はやさ');const speeds=[['slow','ゆっくり'],['normal','ふつう'],['fast','はやい'],['instant','すぐ']];const bs=speeds.map(([v,t])=>{const b=button(t,()=>{progress.speed=v;persist();update()},'speed-choice');b.dataset.speed=v;row.append(b);return b});function update(){bs.forEach((b,i)=>b.setAttribute('aria-pressed',String(progress.speed===speeds[i][0])))}update();return add(box,row)}
function boardShell(title,goBack,opponent,onHole,friend=false,self=me()){const section=el('section','game-shell'),top=player(opponent,friend?`あとの ばん：${opponent.label}　←`:`${opponent.name||'あいて'}　←`),bottom=player(self,friend?`さきの ばん：${self.label}　→`:'じぶん　→'),board=makeBoard(onHole,friend),msg=message();if(friend&&opponent.kind===self.kind){for(const [p,label,seat] of [[top,'あと','second'],[bottom,'さき','first']]){p.node.dataset.sameAvatarSeat=seat;p.node.querySelector('.who').prepend(el('span','seat-mark',label))}}section.append(add(el('div','game-top'),el('h1','',title),back(goBack)),top.node,board.node,bottom.node,add(el('div','message-wrap'),msg.node));root.append(section);return {section,top,bottom,board,msg}}
function celebration(node){const burst=el('div','celebration');burst.setAttribute('aria-hidden','true');for(let i=0;i<18;i++){const dot=el('span','confetti',i%3===0?'★':i%3===1?'✿':'●');dot.style.setProperty('--i',String(i));dot.style.setProperty('--x',`${Math.round((i*61)%290-145)}px`);dot.style.setProperty('--y',`${-45-(i*17)%110}px`);dot.style.setProperty('--c',['#ed99ad','#b19cde','#76c7b5','#efbf65'][i%4]);burst.append(dot)}node.parentElement.append(burst)}
function startGame(level,n,options){
 const resumed=options.resume;options={...options};delete options.resume;
 if(level===3&&!options.friend&&!metTeacher())return setup(false,!!options.challenge);
 clearRound(roundStorage);selected=level;size=n;sideChoice=options.source||'first';const token=enter('game'),friend=!!options.friend,challenge=!!options.challenge&&!friend,replay=!!options.snapshot,credit=resumed?resumed.credit:options.roundCredit||(options.snapshot?null:roundCredit()),initial=resumed?.position||options.snapshot||{board:Array(12).fill(n),turn:options.turn,goals:[0,0]},g={...initial,history:resumed?.history||[],busy:false,done:false,rev:0,marks:[],markKind:'win',last:resumed?.last??-1,lastSource:resumed?.lastSource??-1,lastKind:resumed?.lastKind??null,hintPending:false,hintWanted:false,hintResult:null,analysis:null};
 let teacherExact=null,teacherFallbackPlayed=!!resumed?.teacherFallbackPlayed,analysisPending=0;
 // No partial animation or pending Promise becomes a saved game position.
 function checkpoint(){if(!active(token)||g.done||terminal(g.board)!==null)return;saveRound(roundStorage,{level,n,options:{turn:options.turn,source:options.source||'first',friend,friendAvatars:options.friendAvatars,challenge,snapshot:options.snapshot||null,quick:!!options.quick},credit,position:{board:g.board,turn:g.turn,goals:g.goals},history:g.history.filter(e=>e.committed).map(({board,turn,goals,hole,kind,outcome,proof,noteSaved})=>({board,turn,goals,hole,kind,outcome,proof,noteSaved,committed:true})),last:g.last,lastSource:g.lastSource,lastKind:g.lastKind,teacherFallbackPlayed});}

 const WAIT_NOTICE_MS=250;
 const teacherOpening=side=>teacherFallbackPlayed&&teacherExact?'この たいせんでは、こたえを よめずに うった てが あるよ。 いまは こたえを よめるように なったよ。':teacherWarning(side,options.turn===0?'first':'second',teacherExact!==false);
 const o=opponents[level],ui=boardShell(friend?'ふたりで あそぼう':`${o.name}と あそぼう`,options.returnTo||(()=>setup(friend,challenge)),friend?friendLook(options.friendAvatars?.[1]||'shell'):o,h=>play(h),friend,friend?friendLook(options.friendAvatars?.[0]||progress.avatar):me());
 ui.section.dataset.analysisPending='0';
 const openingNote=el('p','opening-note'),chance=el('p','chance-note'),coach=el('p','coach-note'),praise=el('p','praise-note'),hintNote=el('p','hint-note'),ends=el('div','end-actions'),moreEnds=el('div','end-actions'),actions=el('div','actions-row'),hint=button('ヒント',()=>getHint()),hintToggle=button('',toggleHint,'always-hint'),undo=button('ひとつ もどす',undoMove),again=button('はじめから',restart);let lossBand=null;const assisted=!friend&&!challenge,positionLine=el('p','position-line'),rewind=button('かてる ばんまで もどる',()=>restoreAt(latestWinningTurn(g.history)),'rewind-win');positionLine.hidden=true;rewind.hidden=true;positionLine.setAttribute('role','status');
 if(assisted){actions.classList.add('has-auto-hint');updateHintToggle();actions.append(hint,hintToggle);}if(!challenge)actions.append(undo,again);chance.setAttribute('role','status');ui.section.append(coach,praise,chance,actions,hintNote,ends,speedControl());if(!friend){openingNote.textContent=`${options.turn===0?'じぶんから':'あいてから'}${options.source==='random'?'（じゃんけん）':''}`;ui.section.insertBefore(openingNote,ui.top.node);const prefix=openingNote.textContent+(challenge?'。 ヒントなしで ちょうせん！':'。');
 const applyOpening=side=>{if(assisted){openingNote.hidden=true;return}const warning=level===3?teacherOpening(side):'';openingNote.classList.toggle('teacher-warning',!!warning);openingNote.textContent=prefix+(warning?' '+warning:(!challenge||level===3)&&!replay?' '+openingMessage(side,options.turn,level===3):'')+(!challenge&&level===0?' まめは やさしい れんしゅう あいてだよ。':'')};
 if(assisted)openingNote.hidden=true;if(!replay){if(level===3)applyOpening(initialOpening(n));else openingNote.textContent=prefix;void checkOpening(n).then(side=>{if(active(token)&&!g.done){applyOpening(side);if(side.reason==='conflict'&&g.board.every(x=>x===n)){g.outcome=null;g.statusPending=false;renderPosition()}}}).catch(()=>{});}else openingNote.textContent=prefix;}
 if(!friend){const prize=el('p','round-reward');const updatePrize=side=>{const hide=level===3&&(side.turn===0||side.turn===1)&&side.turn!==options.turn;prize.hidden=hide;prize.textContent=hide?'':`かつと ★ ${winReward(level,n,challenge)}こ`};updatePrize(initialOpening(n));void checkOpening(n).then(side=>{if(active(token))updatePrize(side)});ui.section.append(prize)}
 if(!friend&&level===3){
  ui.top.node.querySelector('.turn-chip').setAttribute('role','status');
  const label=el('p','teacher-note','せんせいの こたえを よんでいるよ…');ui.section.append(label);let responseSeen=false;
  const status=(exact)=>{teacherExact=exact;if(g.hintWanted&&g.hintResult?.advice.kind==='teacher-loss'&&!g.busy&&!g.done)renderHint(g.hintResult.advice);label.textContent=exact?(TEACHER_COPY+(teacherFallbackPlayed?' この たいせんでは、こたえを よめずに うった てが あるよ。':'')):TEACHER_OFFLINE;label.dataset.mode=exact?'exact':'approximate';ui.section.dataset.approximate=String(!exact);if(!replay&&!assisted){const side=initialOpening(n),warning=teacherOpening(side);openingNote.classList.toggle('teacher-warning',!!warning);openingNote.textContent=`${options.turn===0?'じぶんから':'あいてから'}${options.source==='random'?'（じゃんけん）':''}。 ${warning||(!exact?TEACHER_OFFLINE:openingMessage(side,options.turn,true))}`}};
  ui.section.addEventListener('kid-approximate',()=>{responseSeen=true;teacherFallbackPlayed=true;status(false)});ui.section.addEventListener('kid-exact',()=>{responseSeen=true;status(true)});
  void teacherReady(g.board).then(exact=>{if(active(token)&&!responseSeen)status(exact)});
 }
 // Keep the board independent of asynchronous notes and the right-hand controls.
 const playfield=add(el('div','game-playfield'),ui.section.querySelector('.game-top'),ui.top.node,ui.board.node,ui.bottom.node);
 const info=el('div','game-info');info.append(...ui.section.children);ui.section.append(playfield,info);ui.section.classList.add('active-game');
 const recap=el('section','round-tip');recap.hidden=true;info.insertBefore(recap,ends);info.insertBefore(moreEnds,ends);if(assisted){info.insertBefore(positionLine,actions);info.insertBefore(rewind,actions)}
 
 const topName=friend?'あとの ばん':o.name,bottomName=friend?'さきの ばん':'きみ';const actor=t=>t===0?bottomName:topName;
 function restart(){startGame(level,n,friend?{friend:true,friendAvatars:options.friendAvatars,turn:0,returnTo:options.returnTo,selectOpponent:options.selectOpponent}:{turn:options.turn,source:options.source,challenge,quick:options.quick,returnTo:options.returnTo,selectOpponent:options.selectOpponent})}
 // One eligibility check and one snapshot restoration for both ordinary and post-loss undo.
 function undoIndex(){if(g.busy||challenge||(g.done&&(friend||g.winner!==1)))return -1;let i=g.history.length-1;while(i>=0&&!friend&&g.history[i].turn!==0)i--;return i}
 function showFaces(){for(const [side,p] of [[0,ui.bottom],[1,ui.top]])p.mood(g.done?(g.winner===side?'joy':'oops'):g.turn===side?(g.lastKind==='again'?'joy':'think'):'happy')}
 function refreshRewind(){const idx=latestWinningTurn(g.history);rewind.hidden=!assisted||g.busy||idx<0||(!g.done&&g.turn!==0)||(!g.done&&g.outcome!==0)||(g.done&&g.winner!==1)}
 function resolvePosition(board,values){
  const side=initialOpening(n),observed=positionOutcome(board,values);
  if(!board.every(x=>x===n))return observed;
  if(side.reason==='conflict')return null;
  const fact=documentedOpeningOutcome(board,n,side);
  if(fact!==null&&observed!==null&&fact!==observed){openingChecks.set(n,{turn:null,reason:'conflict'});return null}
  return observed??fact;
 }
 function showPosition(){
  if(!assisted)return;
  if(g.done||g.busy||g.turn!==0){positionLine.hidden=true;refreshRewind();return}
  const board=g.board,rev=g.rev;
  if(g.statusBoard!==board||g.statusRev!==rev){
   g.statusBoard=board;g.statusRev=rev;g.outcome=null;g.statusPending=true;g.statusWaitVisible=false;
   const documented=documentedOpeningOutcome(board,n,initialOpening(n));
   if(documented!==null){g.outcome=documented;g.statusPending=false;renderPosition()}else{positionLine.dataset.outcome='pending';positionLine.textContent='';positionLine.hidden=true;}
   const current=()=>active(token)&&g.rev===rev&&g.board===board&&!g.done&&!g.busy&&g.turn===0;
   setTimeout(()=>{if(current()&&g.statusPending){g.statusWaitVisible=true;renderPosition()}},WAIT_NOTICE_MS);
   void getAnalysis().then(a=>{if(!current())return;g.statusPending=false;g.outcome=resolvePosition(board,a);renderPosition()});
  }else renderPosition();
 }
 function renderPosition(){
  if(!assisted||g.done||g.busy||g.turn!==0)return;
  if(g.statusPending){positionLine.dataset.outcome='pending';positionLine.hidden=!g.statusWaitVisible;positionLine.textContent=g.statusWaitVisible?'いまの ようす：しらべているよ…':'';refreshRewind();return}
  positionLine.hidden=false;const value=g.outcome,prev=g.history.filter(e=>e.turn===0&&e.committed).at(-1)?.outcome,hadWin=latestWinningTurn(g.history)>=0;
  const lastOwn=g.history.findLastIndex(e=>e.turn===0&&e.committed),opponentBefore=g.history.slice(lastOwn+1).find(e=>e.turn===1&&e.committed)?.outcome;const chanceNow=value===1&&(prev===0||opponentBefore===1);positionLine.dataset.outcome=value===1?'win':value===0?(level===3?'teacher-loss':'wait'):'unknown';
  positionLine.textContent=value===1?(chanceNow?'チャンス！ かてる ばん！':'いい てを つづければ かてるよ！'):value===0?(level===3?(hadWin||g.history.some(e=>e.turn===0&&e.outcome!==0)?'せんせいに かてない':'はじめから かてない'):hadWin||g.history.some(e=>e.turn===0&&e.outcome!==0)?'かてる てなし・あいての ミスまち':'はじめから あいての ミスまち'):'いまの かちまけは わからないよ';
  if(chanceNow&&g.chanceBoard!==g.board){g.chanceBoard=g.board;tone([660,880,1047],.075)}refreshRewind();
 }
 function updateHintToggle(){hintToggle.textContent=`ヒント ずっと：${alwaysHint?'オン':'オフ'}`;hintToggle.setAttribute('aria-pressed',String(alwaysHint))}
 function toggleHint(){alwaysHint=!alwaysHint;saveAlwaysHint(storage,alwaysHint);updateHintToggle();if(!alwaysHint){g.hintWanted=false;g.marks=[];g.markKind='win';hintNote.textContent=''}show()}
 function updateHintState(can){
  const result=g.hintResult;
  hint.disabled=!can||g.hintPending||!!(result?.comparing&&!result.retryable);
  hintNote.dataset.hintRankState=!can||!g.hintWanted?'hidden':
   g.hintPending||result?.comparing?'pending':result?.advice.recommended?.length?'ready':'unavailable';
 }
 function show(){showFaces();const can=!g.busy&&!g.done&&(friend||g.turn===0);ui.board.render(fixedRing(g.board,g.turn,g.goals),{enabled:can?moves(g.board).map(x=>fixedSlot(x.hole,g.turn)):[],marks:can&&!challenge?g.marks:[],recommended:can&&!challenge&&g.hintWanted&&g.markKind==='win'?(g.hintResult?.advice.recommended??[]):[],last:g.last,source:g.lastSource,inspect:can});ui.board.node.classList.toggle('resist',g.markKind==='resist');ui.board.node.classList.toggle('rule-hint',g.markKind==='rule');ui.top.set(!g.done&&g.turn===1,g.done?'おしまい':`${g.turn===1?'いまの ばん・':''}あと ${stonesLeft(g.board,g.turn,1)}こ`);ui.bottom.set(!g.done&&g.turn===0,g.done?'おしまい':`${g.turn===0?'いまの ばん・':''}あと ${stonesLeft(g.board,g.turn,0)}こ`);updateHintState(can);undo.disabled=undoIndex()<0;showPosition();if(assisted&&can&&alwaysHint&&!g.hintWanted)void getHint(true);}
 function resetHint(){g.rev++;g.marks=[];g.markKind='win';g.hintPending=false;g.hintWanted=false;g.hintResult=null;g.analysis=null;g.analysisBoard=null;g.outcome=null;g.statusBoard=null;g.statusPending=false;hintNote.textContent='';chance.textContent=''}
 function getAnalysis(){if(!g.analysis||g.analysisBoard!==g.board){const p=g.board;g.analysisBoard=p;g.analysis=Promise.resolve().then(()=>kidActions(p,table)).catch(()=>[])}return g.analysis}
 function renderHint(a){g.marks=a.holes;g.markKind=a.kind;hintNote.textContent=a.kind==='teacher-loss'?(teacherExact===true?'かてる ては ないよ。 せんせいは まちがえないよ。':teacherExact===false?'かてる ては ないよ。 '+TEACHER_OFFLINE:'かてる ては ないよ。'):a.kind==='win'?'みどりに ひかる ところは、かてる てだよ！'+(a.recommended?.length?recommendedCopy(a.recommended)+' つぎも かてる てを えらびやすいよ。':'')+(a.holes.some(h=>exactRuleCue(g.board,h).startsWith('この'))?' この ばんで ぜんぶ なくせる ても あるよ。':''):a.kind==='rule'?'かてる ては まだ わからないよ。 '+a.text:a.kind==='resist'?`むらさきは ねばる て。 すぐ あいての ばんに なる ての なかで、あいての かてる てが いちばん すくないよ。`:'いまは かてる てが ないよ。 あいての まちがいを まって、ねばろう！'}
 async function compareHints(board,values,result,current){
  const sameRequest=()=>current()&&g.hintResult===result;
  result.comparing=true;
  // Release only the retry button after 350 ms. Do not settle the comparison.
  const unlock=setTimeout(()=>{
   if(sameRequest()){result.retryable=true;hint.disabled=false}
  },WIN_HINT_LIMITS.ms);
  const ranks=await rankMatchHints(board,values,table);
  clearTimeout(unlock);
  if(!sameRequest())return;
  result.comparing=false;result.retryable=!ranks;
  if(ranks)result.advice={...result.advice,recommended:recommendedHoles(ranks)};
  if(g.hintWanted)renderHint(result.advice);
  show();
 }
 // One request/result per turn for automatic hints; explicit manual retries
 // remain possible when the table could not supply a complete answer.
 async function getHint(automatic=false){
  if(!active(token)||g.busy||g.done||g.turn!==0||!assisted)return;
  g.hintWanted=true;
  if(g.hintPending){hintNote.textContent='いい てを さがしているよ…';return}
  if(g.hintResult&&(automatic||!g.hintResult.retryable)){renderHint(g.hintResult.advice);show();return}
  const rev=g.rev,board=g.board,current=()=>active(token)&&g.rev===rev&&g.board===board&&!g.done&&!g.busy&&g.turn===0;
  g.hintPending=true;if(!g.analysis)g.statusBoard=null;hintNote.textContent='いい てを さがしているよ…';show();
  try{
   const values=await getAnalysis();if(!current())return;
   let a=level===3&&positionOutcome(board,values)===0?{kind:'teacher-loss',holes:[]}:await hintAdvice(values,table);
   if(!current())return;
   const incomplete=!values.length||values.some(v=>v.value!==0&&v.value!==1);
   if(a.kind==='unknown')a=ruleHint(board);
   if(incomplete)g.analysis=null;
   g.outcome=resolvePosition(board,values);renderPosition();
   g.hintResult={advice:a,retryable:incomplete||a.kind==='loss'};
   if(g.hintWanted)renderHint(a);
   if(a.kind==='win'&&a.holes.length>=2&&!incomplete)void compareHints(board,values,g.hintResult,current);
  }catch{if(current()){const a=ruleHint(board);g.hintResult={advice:a,retryable:true};if(g.hintWanted)renderHint(a)}}
  finally{if(current()){g.hintPending=false;show()}}
 }
 function finish(winner){if(g.done)return;clearRound(roundStorage);let reward=0;g.winner=winner;g.done=true;g.busy=false;const wasMet=metTeacher(),eligible=!friend&&credit&&!credit.claimed;if(eligible){const desired=winner===0?(challenge?3:2):1;if(desired>credit.growth){const before=progress.growth[progress.avatar],first=credit.growth===0,r=growPet(progress,desired-credit.growth,first?'games':null);credit.growth=desired;if(winner===0&&!credit.winMemory){progress.memories[progress.avatar].wins++;credit.winMemory=true}ui.bottom.refresh(me());growthFeedback(ui.msg.node,r,r.points-before);persist()}}show();if(challenge&&!replay){if(winner===0)claimRoundWin(credit);const earned=winner===0&&!progress.challengeWins[options.turn];reward=recordChallenge(progress,options.turn,winner===0,level,n);persist();if(earned)showStickerReward(ui.msg.node,`challenge${options.turn}`,'ヒントなしで かてた！')}coach.textContent='';praise.textContent='';chance.textContent='';if(friend){ui.msg.set(`${actor(winner)}の かち！ ふたりとも よく あそんだね！`,true);tone([523,659,784,1047],.14);celebration(ui.msg.node)}else if(winner===0){if(!challenge&&claimRoundWin(credit)){const earned=[];if(!progress.wins[level])earned.push([`friend${level}`,`${o.name}に かてた！`]);if(!progress.sideWins[options.turn])earned.push([options.turn===0?'first':'second',options.turn===0?'さきから かてた！':'あとから でも かてた！']);reward=recordWin(progress,level,options.turn,n);persist();for(const [id,label] of earned)showStickerReward(ui.msg.node,id,label)}ui.msg.set(replay&&!reward?(credit?'やったね！ きみの かち！ この たいせんの ★は もう もらったよ。':'やったね！ れんしゅうで かてたよ！'):challenge?`やったね！ きみの かち！ ★ ${reward}こ ゲット！ ちょうせんの シールに きろくしたよ！`:`やったね！ きみの かち！ ★ ${reward}こ ゲット！${options.turn===1?' あとから でも かてたね！':''}`,true);announceTeacher(ui.msg.node,wasMet);tone([523,659,784,1047],.14);celebration(ui.msg.node)}else{ui.msg.set(`${actor(winner)}の かち！ きみも よく がんばったね！`,false,'cheer');tone([523,659],.12)}const rematch=button('もういっかい！',restart,'primary-action');const nextOpponent=button(winner===0&&!friend&&level<3?'つぎの ともだちを えらぶ':'ともだちを えらぶ',()=>{if(winner===0&&!friend&&level<3)selected=level+1;if(options.selectOpponent)options.selectOpponent();else setup(friend,challenge)},'next-opponent');ends.replaceChildren(rematch,nextOpponent);ui.msg.node.after(ends);ui.msg.node.parentElement.classList.add('round-result');actions.hidden=true;hintNote.textContent='';if(g.done&&undoIndex()>=0){ui.section.classList.add('loss-ended');lossBand=selectionAction(add(el('div','loss-controls'),rematch,undo,nextOpponent,rewind));refreshRewind();info.scrollTop=0;}if(replay&&credit)moreEnds.append(button('ここから もういっかい',()=>startGame(level,n,{...options,roundCredit:credit,challenge:false}),'review-button'));moreEnds.append(button('ふりかえり',()=>reviewGame(token,g,level,n,{...options,roundCredit:credit},g.recapMatch),'review-button'));if(!friend){showRecap()}else{recap.hidden=false;recap.replaceChildren(el('h2','','きょうの こつ'),el('p','',ruleRecap(g.history.at(-1))))}revealResult(ui.msg.node,ends,{move:false});}
 function showRecap(){
  if(friend||!g.done||!active(token)||g.recapMatch)return;const entries=g.history.filter(x=>x.turn===0);
  const x=entries.find(e=>e.proof);recap.hidden=false;
  if(x){g.recapMatch={x,proof:x.proof};if(g.winner===0){recap.hidden=true;recap.replaceChildren();return}recap.replaceChildren(el('h2','','ここが ポイント！'),el('p','',`${holeNumber(x.hole,x.turn)}ばんの かわりに ${x.proof.wins.map(h=>holeNumber(h,x.turn)).join('・')}ばんを えらぶと、かてる てだったよ。 えらんだ ては、あいてが まちがえなければ かてなかったよ。`),button('ここから やってみる！',()=>startGame(level,n,{turn:options.turn,source:options.source,snapshot:{board:x.board,turn:x.turn,goals:x.goals},roundCredit:g.winner===1||replay&&credit?credit:null,returnTo:options.returnTo}),'review-button'));}
  else if(!recap.hasChildNodes()){const last=entries.at(-1);const bonus=entries.find(e=>e.kind==='again');recap.replaceChildren(el('h2','','きょうの こつ'),el('p','',ruleRecap(last?.kind==='end'?last:bonus||last)));}
 }
 async function play(slot){const h=g.turn===0?slot:slot-7;if(!active(token)||g.busy||g.done||(!friend&&g.turn!==0))return;if(!Number.isInteger(h)||h<0||h>5){ui.msg.set('いまは じぶんの ばんの あなを えらんでね。',false,'think');return}if(!g.board[h]){ui.msg.set('ここは 0こ だよ。 たまが ある あなを えらんでね。',false,'think');return}g.busy=true;praise.textContent='';const analysis=getAnalysis(),knownOutcome=g.outcome;resetHint();show();await apply(h,analysis,knownOutcome);if(!active(token)||g.done)return;if(!friend&&g.turn===1)await aiLoop();else{g.busy=false;show()}}
 async function apply(h,analysis=null,knownOutcome=null){const examined=g.board;analysis=analysis||Promise.resolve().then(()=>kidActions(examined,table)).catch(()=>[]);const mover=g.turn,plan=planMove(g.board,g.turn,g.goals,h),entry={board:g.board,turn:g.turn,goals:g.goals,hole:h,analysis,kind:plan.kind,outcome:knownOutcome,proof:null,committed:false,noteSaved:false};if(!friend&&plan.kind!=='end'&&table.autoPrefetch)table.schedulePrepare(plan.board,{delay:0});g.history.push(entry);g.lastKind=null;showFaces();function saveNote(){if(!friend&&entry.turn===0&&!replay&&entry.committed&&!entry.noteSaved&&active(token)&&g.history.includes(entry)&&entry.noteProof){entry.noteSaved=true;if(rememberMistake(progress,entry.board,entry.noteProof))persist();if(!g.done)checkpoint()}}analysisPending++;ui.section.dataset.analysisPending=String(analysisPending);void analysis.then(a=>{const observed=positionOutcome(entry.board,a);entry.outcome=observed===null?knownOutcome:knownOutcome===null||knownOutcome===observed?observed:null;entry.proof=reviewEvidence(a,h);if(active(token)&&g.history.includes(entry)){if(!g.busy&&g.turn===0&&!g.done&&g.statusBoard===g.board)renderPosition();refreshRewind()}entry.noteProof=notebookEvidence(entry.board,a,h);saveNote();if(active(token)&&g.history.includes(entry)){if(g.done)showRecap();else if(entry.committed)checkpoint()}}).catch(()=>{}).finally(()=>{ui.section.dataset.analysisPending=String(--analysisPending)});coach.textContent='';ui.msg.set(`${actor(mover)}が ${holeNumber(h,mover)}ばんから ${entry.board[h]}こ くばるよ…`,false,'think');const ok=await ui.board.animate(plan,()=>active(token));if(!ok)return;g.board=plan.board;g.turn=plan.turn;g.goals=plan.goals;g.last=plan.frames.at(-1).to;g.lastSource=plan.source;g.lastKind=plan.kind;entry.committed=true;if(plan.kind!=='end')checkpoint();saveNote();tone(plan.kind==='again'?[620,820]:[550]);if(plan.kind==='end'){finish(plan.winner);return}show();const remaining=stonesLeft(g.board,g.turn,mover);if(plan.kind==='again'){ui.msg.set(mover===0&&!friend?'ゴール！ もういっかい できるよ！':`${actor(mover)}は ゴール！ もういっかい！`,true);coach.textContent=`${moveComment(actor(mover),entry,plan)} あと ${remaining}こ。`}else{ui.msg.set(g.turn===0&&!friend?`きみの ばん！ ${moveComment(actor(mover),entry,plan)}`:`${actor(g.turn)}の ばんだよ。`);coach.textContent=`${moveComment(actor(mover),entry,plan)} あと ${remaining}こ。`}
  // Only praise a confirmed winning action; late results must not overwrite later moves/screens.
  if(analysis&&!challenge&&!friend)analysis.then(a=>{if(active(token)&&!g.done&&g.history.filter(x=>x.turn===0).at(-1)===entry&&a.some(x=>x.hole===h&&x.value===1)){praise.textContent=`★ さっきは かてる てを えらべたよ！`;tone([659,880],.07)}});
 }
 async function aiLoop(){
 while(active(token)&&!g.done&&g.turn===1){
  const analysis=o.level===4?getAnalysis():null;
  await wait(reduceMotion.matches||progress.speed==='instant'?30:300);if(!active(token))return;
  let chosen;const thinking=setTimeout(()=>{if(active(token)){ui.top.node.classList.add('opponent-thinking');ui.top.set(true,'かんがえているよ…')}},WAIT_NOTICE_MS);
  try{chosen=await kidChoose(g.board,o.level,table,Math.random)}catch{chosen=o.level===4?advancedFallback(g.board):{move:shallow(g.board),exact:false}}
  finally{clearTimeout(thinking);ui.top.node.classList.remove('opponent-thinking');ui.top.set(true,`いまの ばん・あと ${stonesLeft(g.board,g.turn,1)}こ`)}
  if(!active(token))return;if(!chosen.move)return;
  if(o.level===4){ui.section.dispatchEvent(new Event(chosen.exact?'kid-exact':'kid-approximate'));if(!chosen.exact&&!challenge)hintNote.textContent=TEACHER_OFFLINE;}
  await apply(chosen.move.hole,analysis)
 }if(active(token)&&!g.done){g.busy=false;show()}}
 function undoMove(){restoreAt(undoIndex())}
 function restoreAt(i){if(i<0||g.busy||challenge||friend&&g.done||g.done&&g.winner!==1)return;const old=g.history[i],ended=g.done;g.board=old.board;g.turn=old.turn;g.goals=old.goals;g.history.length=i;g.last=-1;g.lastSource=-1;g.lastKind=null;
  if(ended){ui.msg.node.parentElement.querySelector('.growth-reward')?.remove();g.done=false;g.winner=null;g.recapMatch=null;recap.hidden=true;recap.replaceChildren();ends.replaceChildren();moreEnds.replaceChildren();info.append(ends);ui.msg.node.parentElement.classList.remove('round-result');actions.insertBefore(undo,again);actions.hidden=false;info.insertBefore(rewind,actions);lossBand?.remove();lossBand=null;document.documentElement.classList.remove('selection-active');ui.section.classList.remove('loss-ended');}
  resetHint();if(!friend&&table.autoPrefetch)table.schedulePrepare(g.board);coach.textContent='';praise.textContent='';ui.msg.set('もどったよ。 ちがう ても ためしてね。');checkpoint();show();if(ended){info.scrollTop=0;document.body.scrollTop=0;window.scrollTo(0,0)}}
 ui.msg.set(resumed?(g.turn===0?'つづきから！ きみの ばんだよ。':`つづきから！ ${actor(g.turn)}の ばんだよ。`):g.turn===0?(friend?'したの ひとから はじめよう！':'きみの ばん！ したの たまを えらんでね。'):`${o.name}から はじめるよ。 きみは あとから！`);if(!friend&&table.autoPrefetch)table.schedulePrepare(g.board);if(!friend&&g.turn===1)g.busy=true;checkpoint();show();if(g.busy)void aiLoop();
 // Restore any analysis that was still in flight when the tab reloaded. The
 // notebook remains deduplicated by board and only certified moves are saved.
 if(resumed&&!friend&&!replay)for(const entry of g.history.filter(e=>e.turn===0&&!e.noteSaved)){
  analysisPending++;ui.section.dataset.analysisPending=String(analysisPending);entry.analysis=Promise.resolve().then(()=>kidActions(entry.board,table)).catch(()=>[]);
  void entry.analysis.then(a=>{if(!active(token)||!g.history.includes(entry))return;const observed=positionOutcome(entry.board,a);if(observed!==null)entry.outcome=observed;entry.proof=reviewEvidence(a,entry.hole);const proof=notebookEvidence(entry.board,a,entry.hole);if(proof){entry.noteSaved=true;if(rememberMistake(progress,entry.board,proof))persist()}if(g.done)showRecap();else{checkpoint();refreshRewind()}}).finally(()=>{ui.section.dataset.analysisPending=String(--analysisPending)});
 }

}
// R8: replay the actual match, or follow one exact winning line from a proven mistake.
// No guessing and no rewards in either review mode.
function reviewGame(oldToken,g,level,n,options,selectedMatch=null){
 if(!active(oldToken))return;
 const token=enter('review'),history=g.history.filter(x=>x.committed),friend=!!options.friend,match=selectedMatch||(()=>{const x=history.find(e=>e.proof);return x?{x,proof:x.proof}:null})();
 let index=match?history.indexOf(match.x):0,branch=null,busy=false;
 const top=friend?friendLook(options.friendAvatars?.[1]||'shell'):opponents[level],bottom=friend?friendLook(options.friendAvatars?.[0]||progress.avatar):me();
 const actor=t=>friend?(t===0?'さきの ばん':'あとの ばん'):t===0?'きみ':opponents[level].name;
 const ui=boardShell('たいせんの ふりかえり',options.returnTo||home,top,()=>{},friend,bottom);
 const title=ui.section.querySelector('.game-top'),field=add(el('div','review-field'),title,ui.top.node,ui.board.node,ui.bottom.node);
 const result=el('p','review-result',`この たいせん：${actor(g.winner)}の かち！`),moments=el('section','review-moments');
 const stepLabel=el('p','review-step'),copy=el('p','review-copy'),nav=el('div','review-nav'),links=el('div','review-links');
 const info=add(el('div','review-info'),result,moments,stepLabel,ui.msg.node.parentElement,copy,nav,links,speedControl());
 ui.section.classList.add('review-shell');ui.section.replaceChildren(field,info);
 const actual=()=>index<history.length?history[index]:{board:g.board,turn:g.turn,goals:g.goals};
 function setPlayers(pos,done=false,winner=g.winner){ui.top.set(!done&&pos.turn===1,done?'おしまい':null);ui.bottom.set(!done&&pos.turn===0,done?'おしまい':null);ui.top.mood(done?(winner===1?'joy':'oops'):pos.turn===1?'think':'happy');ui.bottom.mood(done?(winner===0?'joy':'oops'):pos.turn===0?'think':'happy')}
 function listMoments(){const found=history.map((e,i)=>({e,i})).filter(x=>x.e.proof),waiting=history.some(x=>!x.checked),unknown=history.some(x=>x.checked&&x.unknown);moments.replaceChildren(el('h2','','かちまけが かわった ところ'));if(!found.length)moments.append(el('p','',waiting?'たいせんの てを たしかめているよ…':unknown?'こたえを よめない ところが あったよ。 わかった ところでは、みつからなかったよ。':'この たいせんでは、みつからなかったよ。'));else{const row=el('div','review-moment-list');for(const {e,i} of found){const b=button(`${i+1}てめ・${actor(e.turn)}`,()=>{index=i;actualView()},'review-moment');b.dataset.reviewMoment=i;b.setAttribute('aria-pressed',String(i===index&&!branch));row.append(b)}moments.append(row);if(unknown)moments.append(el('p','','こたえを よめた ところだけ ならべているよ。'))}}
 function actualView(){
  branch=null;busy=false;const pos=actual(),entry=history[index],proof=entry?.proof;
  setPlayers(pos,!entry);ui.board.render(fixedRing(pos.board,pos.turn,pos.goals),{marks:(proof?.wins||[]).map(h=>fixedSlot(h,pos.turn)),last:entry?fixedSlot(entry.hole,entry.turn):-1});listMoments();
  stepLabel.textContent=`じっさいの て　${Math.min(index+1,history.length)} / ${history.length}${entry?'':'・おしまい'}`;
  if(proof){ui.msg.set(`${actor(entry.turn)}の ${holeNumber(entry.hole,entry.turn)}ばんで、かてる かたちが かわったよ。 みどりの ${proof.wins.map(h=>holeNumber(h,entry.turn)).join('・')}ばんは かてる てだったよ。`,false,'think');copy.textContent=`ちゃいろは えらんだ て。 この あと あいてが かてる てを つづけると、${actor(entry.turn)}は かてないよ。 ${exactRuleCue(entry.board,entry.hole)}`}
  else if(entry){const plan=planMove(entry.board,entry.turn,entry.goals,entry.hole);ui.msg.set(`${actor(entry.turn)}が ${holeNumber(entry.hole,entry.turn)}ばんから ${entry.board[entry.hole]}こ くばったよ。`);copy.textContent=moveComment(actor(entry.turn),entry,plan)+(entry.unknown?' この ての かちまけは、いまは たしかめられないよ。':'')}
  else{ui.msg.set(`${actor(g.winner)}の かち！`);copy.textContent=ruleRecap(history.at(-1))}
  const prev=button('‹ まえの て',()=>{index--;actualView()}),next=button('つぎの て ›',actualNext,'primary-action');prev.disabled=index===0;next.disabled=!entry;nav.replaceChildren(prev,next);if(proof)nav.append(button('かてる ての さきを みる',()=>beginBranch(entry,proof),'review-button review-line'));
  links.replaceChildren();if(proof)links.append(button('ここから やってみる！',()=>startGame(level,n,{...options,challenge:false,roundCredit:!friend&&(g.winner===1||options.snapshot&&options.roundCredit)?options.roundCredit:null,returnTo:()=>reviewGame(epoch,g,level,n,options,{x:entry,proof}),snapshot:{board:entry.board,turn:entry.turn,goals:entry.goals}}),'review-button'));
  links.append(button('もう1かい はじめから',()=>startGame(level,n,{...options,snapshot:null,roundCredit:undefined,returnTo:()=>reviewGame(epoch,g,level,n,options,match)})));
 }
 async function actualNext(){if(busy||!history[index])return;busy=true;nav.querySelectorAll('button').forEach(b=>b.disabled=true);const x=history[index],plan=planMove(x.board,x.turn,x.goals,x.hole);ui.msg.set(`${actor(x.turn)}が ${holeNumber(x.hole,x.turn)}ばんから ${x.board[x.hole]}こ くばるよ…`);if(!await ui.board.animate(plan,()=>active(token)))return;index++;actualView()}
 function beginBranch(entry,proof){if(busy)return;branch={board:entry.board,turn:entry.turn,goals:entry.goals,beneficiary:entry.turn,first:proof.wins.slice(),steps:0,move:null};void branchView()}
 async function branchView(){
  if(!active(token)||!branch)return;const b=branch;busy=true;setPlayers(b,terminal(b.board)!==null,terminal(b.board)===1?b.turn:1-b.turn);ui.board.render(fixedRing(b.board,b.turn,b.goals));stepLabel.textContent=`かてる ての みち　${b.steps}て`;
  const backTo=button('じっさいの てに もどる',actualView,'review-button');nav.replaceChildren(backTo);links.replaceChildren();copy.textContent='';
  const t=terminal(b.board);if(t!==null){const winner=t===1?b.turn:1-b.turn;ui.msg.set(`0こに なった！ ${actor(winner)}の かち！`,true);copy.textContent='かてる てを つづけた 1つの れいだよ。';busy=false;return}
  ui.msg.set('こたえを たしかめているよ…',false,'think');
  const m=b.first?moves(b.board).find(m=>b.first.includes(m.hole)):reviewContinuation(b.board,b.turn===b.beneficiary?0:1,await kidActions(b.board,table));
  if(!active(token)||branch!==b)return;busy=false;
  if(!m){ui.msg.set('ここから さきの こたえは いまは よめないよ。',false,'think');copy.textContent='わからない ては、かてる てと いわないよ。';return}
  b.move=m;const winning=b.turn===b.beneficiary,slot=fixedSlot(m.hole,b.turn);ui.board.render(fixedRing(b.board,b.turn,b.goals),{marks:winning?[slot]:[],last:winning?-1:slot});
  ui.msg.set(winning?`${actor(b.turn)}の ${holeNumber(m.hole,b.turn)}ばんは かてる て！`:`${actor(b.turn)}の てを 1つ みてみよう。`,false,'think');
  copy.textContent=winning?'さいごの たまの いきさきと、つぎの ばんを みてね。':`${actor(b.beneficiary)}が かてる てを つづければ、どの てでも ${actor(b.turn)}は かてないことを たしかめたよ。`;
  nav.prepend(button('つぎの てを みる ›',branchNext,'primary-action'));
 }
 async function branchNext(){if(busy||!branch?.move)return;busy=true;const b=branch,plan=planMove(b.board,b.turn,b.goals,b.move.hole);nav.querySelectorAll('button').forEach(x=>x.disabled=true);if(!await ui.board.animate(plan,()=>active(token)&&branch===b))return;branch={board:plan.board,turn:plan.turn,goals:plan.goals,beneficiary:b.beneficiary,first:null,steps:b.steps+1,move:null};await branchView()}
 actualView();
 history.forEach((x,i)=>{const request=x.analysis||Promise.resolve().then(()=>kidActions(x.board,table));void request.then(a=>{x.proof=reviewEvidence(a,x.hole);x.checked=true;x.unknown=positionOutcome(x.board,a)===null||a.some(m=>m.value!==0&&m.value!==1);if(active(token)){listMoments();if(!branch&&!busy&&index===i)actualView()}}).catch(()=>{x.checked=true;x.unknown=true;if(active(token))listMoments()})});
}

function practiceRewardCopy(){return el('p','practice-reward-rule','はじめて せいかいで ★1こ・そだつ ちから +1。 もう できた もんだいも あそべるよ。')}
function practiceMenu(){
 enter('practice');root.append(heading('れんしゅう しよう'),practiceRewardCopy(),add(el('div','home-options'),
  homeCard('●','あそびかた','4つの ステップ',()=>lesson(0),true),
  homeCard('🌱','4こずつの はじめの れんしゅう','さきの ばん・あとの ばん',openingMenu),
  homeCard('✦','かてる て クイズ','ばんごうを えらぼう',()=>puzzleMenu()),
  homeCard('●','さいごは どこ？',`${COUNTING_QUESTIONS.length}もん・たまを かぞえよう`,countMenu),
  homeCard('✎','みなおし ノート',`${progress.notes.length}もん・もういちど ためそう`,noteMenu),
  homeCard('✿','こつ カード','すこしずつ やってみよう',tipMenu)));
}
// All three numbered exercises use one post-answer action policy. Move the
// next action out of the ordinary navigation, rather than duplicating it.
// Compact displays must show the actual result and its next action, not just
// the board. Move the existing controls (never duplicate them), and scroll the
// result into the usable viewport below the sticky header.
const compactResult=()=>matchMedia('(max-width:620px), (orientation:landscape) and (max-height:520px)').matches;
function revealResult(message,controls,{move=true}={}){
 if(!compactResult()){
  if(move)return;
  const header=document.querySelector('.topbar').getBoundingClientRect(),band=root.querySelector('.selection-action');
  const bottom=band?band.getBoundingClientRect().top:innerHeight;
  const targets=[message,...root.querySelectorAll('.round-result .end-actions button,.loss-controls button:not([hidden])')];
  if(targets.every(e=>{const r=e.getBoundingClientRect();return r.top>=header.bottom&&r.bottom<=(band&&band.contains(e)?innerHeight:bottom)+1}))return;
 }
 if(move){message.after(controls);message.parentElement.classList.add('compact-result')}
 // Synchronous layout/scroll: callers and assistive technology see the final state.
 message.scrollIntoView({block:'start',inline:'nearest'});
}
function answerActions(actions,next,{correct,retry,finishLabel,finish,finishButton=null,secondary=[],retryClass='',hideNextOnRetry=false}){
 if(correct||hideNextOnRetry)next.remove();
 const primary=correct?(next.disabled?(finishButton||button(finishLabel,finish)):next):button('やりなおす',retry,retryClass);
 primary.classList.add('primary-action');
 actions.classList.add('answer-actions');actions.dataset.correct=String(correct);actions.replaceChildren(primary,...secondary);
 const message=actions.closest('.game-shell')?.querySelector('.game-message');if(message)revealResult(message,actions);
}
function countMenu(){
 enter('count-list');const panel=el('section','practice-panel'),grid=el('div','question-grid quiz-question-grid');
 root.append(heading('さいごは どこ？',practiceMenu),panel);panel.append(practiceRewardCopy(),el('p','quiz-progress',`${COUNTING_QUESTIONS.length}もんの うち ${COUNTING_QUESTIONS.filter(q=>progress.practiceDone.includes('count:'+q.id)).length}もん できたよ。`),grid);
 for(const [i,q] of COUNTING_QUESTIONS.entries()){const solved=progress.practiceDone.includes('count:'+q.id),b=add(button('',()=>countPractice(i),'question-number'),el('strong','',`${i+1}もんめ`),el('small','',solved?'せいかい':'まだ'));b.dataset.countQuestion=i;b.dataset.solved=String(solved);b.setAttribute('aria-label',`${i+1}もんめ・${solved?'せいかい':'まだ'}`);grid.append(b)}
}
// A counting problem is always voluntary and uses the same sow path as a match.
function countPractice(index=0){
 index=Math.max(0,Math.min(COUNTING_QUESTIONS.length-1,index));
 const token=enter('count-practice'),q=COUNTING_QUESTIONS[index],target=lastLanding(q.board,0,q.hole);let busy=false,done=false;
 const ui=boardShell(`さいごは どこ？ ${index+1}もんめ`,countMenu,opponents[0],answer),controls=el('div','actions-row'),nav=el('div','exercise-navigation'),previous=button('まえの もんだい',()=>countPractice(index-1)),next=button('つぎの もんだい',()=>countPractice(index+1));previous.disabled=index===0;next.disabled=index+1===COUNTING_QUESTIONS.length;nav.append(previous,next,button('もんだいの いちらん',countMenu));
 ui.top.set(false);ui.bottom.set(true);ui.msg.set(`${holeNumber(q.hole)}ばんの ${q.board[q.hole]}こ。 さいごに はいる ところを おしてね。`,false,'think');

 ui.board.node.classList.add('count-answer-board');ui.board.render(fixedRing(q.board,0),{source:q.hole,guess:true});ui.section.append(practiceRewardCopy(),el('p','lesson-copy',`${COUNTING_QUESTIONS.length}もんの うち ${index+1}もんめ。 みじかく くばる もんだいから ならんでいるよ。`),controls,nav,speedControl());
 async function answer(slot){
  if(busy||done||!active(token))return;busy=true;const plan=planMove(q.board,0,[0,0],q.hole);
  if(!await ui.board.animate(plan,()=>active(token)))return;done=true;busy=false;
  ui.board.render(fixedRing(plan.board,plan.turn,plan.goals),{last:target,source:q.hole});const correct=slot===target;
  if(correct){const earned=earnPractice('count:'+q.id,ui.msg.node);ui.msg.set(earned?'せいかい！ ★1こ ゲット！ かぞえられたね！':'せいかい！ かぞえられたね！',true);ui.bottom.refresh(me());ui.bottom.mood('joy');tone([523,659,784,1047],.14);celebration(ui.msg.node)}
  else ui.msg.set('おしい！ さいごの たまは ちゃいろの わくだよ。 もういちど かぞえてみよう。',false,'think');
  answerActions(controls,next,{correct,retry:()=>countPractice(index),hideNextOnRetry:true,finishLabel:'れんしゅうへ もどる',finish:practiceMenu});
 }
}
let openingContent=null;
async function readOpeningContent(){if(!openingContent){const r=await fetch('./content/kids-opening.json',{credentials:'omit'});if(!r.ok)throw Error('content');const d=await r.json();if(d.version!==1||d.initial!==4||d.depth!==5||!d.nodes?.['']||!Array.isArray(d.firstTurns))throw Error('version');openingContent=d}return openingContent}
const pathLabel=numbers=>numbers.map(n=>`${n}ばん`).join(' → ');
async function openingMenu(learner=null,returnTo=practiceMenu){
 const token=enter('opening-menu'),panel=el('section','practice-panel opening-menu');root.append(heading('4こずつの はじめの れんしゅう',returnTo),panel);panel.append(el('p','','れんしゅうを よんでいるよ…'));
 try{
  const data=await readOpeningContent();if(!active(token))return;
  if(learner===1||learner===2)return openingPractice(data,learner,'',returnTo===practiceMenu?openingMenu:returnTo);
  panel.replaceChildren(el('p','lesson-copy','はじめの 5てを、ばんを みながら ためそう。 どちらから はじめる？'),practiceRewardCopy());
  const choices=el('div','opening-choice-grid');
  const first=homeCard(opponents[2],'さきの ばん','かてる かたちを つづけよう',()=>openingPractice(data,1),true);first.dataset.openingSide='first';
  const second=homeCard(opponents[2],'あとの ばん','ねばって、チャンスを つかもう',()=>openingPractice(data,2));second.dataset.openingSide='second';
  choices.append(add(el('section','opening-choice'),first,el('p','','かてる てを えらびつづけよう。 あいての てが かわっても、かてる みちを さがそう。')),
   add(el('section','opening-choice'),second,el('p','','あいての かてる てが すくなくなるように ねばろう。 あいてが まちがえたら、じぶんの かてる てを えらぼう。')));
  panel.append(choices,el('p','lesson-copy','あいての ては、じぶんで えらんで ためせるよ。「おまかせ」なら、あいてが えらぶよ。'));
 }catch{if(active(token))panel.replaceChildren(el('p','','いまは れんしゅうを よめないよ。 もういちど ためそう。'),button('もういっかい',()=>openingMenu(learner,returnTo),'primary-action'))}
}
function openingPractice(data,learner,scenario='',returnTo=openingMenu){
 const token=enter('opening-practice');let path='',goals=[0,0],busy=false,done=false,marked=false,last=-1,source=-1,accepted=0;const ranksByPath=new Map();let lessonValues=null;
 // Keep this lesson self-contained: use only its already loaded certified tree.
 const lessonHintTable={hintValue(board){if(!lessonValues){lessonValues=new Map();for(const node of Object.values(data.nodes)){if(!Array.isArray(node.board)||![0,1].includes(node.win))continue;const key=node.board.join(',');lessonValues.set(key,lessonValues.has(key)&&lessonValues.get(key)!==node.win?null:node.win)}}return lessonValues.get(board.join(','))??null}};
 const ui=boardShell(learner===1?'さきの ばんの れんしゅう':'あとの ばんの れんしゅう',returnTo,opponents[2],slot=>{const node=openingLessonNode(data,path,learner);if(node&&!busy&&!done&&node.turn===0&&slot<6)void playLesson(slot)});
 const step=el('div','opening-step'),trace=el('p','opening-trace'),copy=el('p','opening-copy'),controls=el('div','opening-controls'),reply=el('div','opening-replies'),finishBox=el('div','opening-finish');
 const field=add(el('div','review-field'),ui.section.querySelector('.game-top'),ui.top.node,ui.board.node,ui.bottom.node),info=add(el('div','review-info opening-info'),step,trace,ui.section.querySelector('.message-wrap'),copy,controls,reply,finishBox,practiceRewardCopy(),speedControl());ui.section.append(field,info);ui.section.classList.add('review-shell','opening-shell');
 // On a losing turn, the supplied tree gives the same immediate-reply counts
 // used for purple hints. The winning status itself is never guessed.
 function choices(node){
  if(node.win===1)return {holes:node.wins,kind:'win'};
  const scores=moves(node.board).map(m=>({m,next:openingLessonNext(data,path,m.hole,learner)})).filter(x=>x.next&&x.next.node.turn===1).map(x=>({hole:x.m.hole,count:x.next.node.wins.length}));
  if(scores.length){const min=Math.min(...scores.map(x=>x.count));return {holes:scores.filter(x=>x.count===min).map(x=>x.hole),kind:'resist'}}
  return {holes:moves(node.board).filter(m=>openingLessonNext(data,path,m.hole,learner)).map(m=>m.hole),kind:'try'};
 }
 function render(){const node=openingLessonNode(data,path,learner);if(!node)return;const can=!busy&&!done&&!node.boundary&&node.turn===0,advice=can?choices(node):null;ui.board.render(fixedRing(node.board,node.turn,goals),{enabled:can?moves(node.board).map(m=>m.hole):[],marks:can&&marked?advice.holes:[],recommended:can&&marked&&advice.kind==='win'?recommendedHoles(ranksByPath.get(path)?.result):[],last,source});ui.board.node.classList.toggle('resist',can&&marked&&advice.kind==='resist');ui.top.set(!done&&node.turn===1);ui.bottom.set(!done&&node.turn===0);step.textContent=`はじめの れんしゅう　5ての うち ${path.length}て`;trace.textContent=path?`ここまで：${pathLabel(openingPathNumbers(path,learner))}`:'まずは 4こずつ';}
 function stop(){busy=false;done=true;controls.replaceChildren();reply.replaceChildren();finishBox.replaceChildren(button('れんしゅうに もどる',openingMenu));ui.msg.set('ここから さきは、こたえを たしかめられないよ。',false,'think');copy.textContent='わからない てを、かてる てとは いわないよ。';render()}
 function view(messageText=null){
  if(!active(token))return;const node=openingLessonNode(data,path,learner);if(!node)return stop();if(node.boundary)return complete(node);busy=false;render();reply.replaceChildren();controls.replaceChildren();finishBox.replaceChildren();
  if(node.turn===0){
   const advice=choices(node),winning=advice.kind==='win';ui.msg.set(messageText||(winning?'きみの ばん！ かてる てを さがそう。':'きみの ばん。 かてる ては ないけれど、ねばろう！'),false,'think');
   copy.textContent=winning?'いまは かてる みちが あるよ。 その みちを つづけよう。':advice.kind==='resist'?'すぐ あいての ばんに なる ての なかで、あいての かてる てが いちばん すくない てを さがそう。':'いまは もういっかい できる てを ためして、つぎの ばんを みよう。';
   controls.append(button('ヒント',()=>{if(busy||done)return;marked=true;render();copy.textContent=advice.kind==='win'?`みどりの ${advice.holes.map(h=>holeNumber(h,node.turn)).join('・')}ばんが かてる てだよ。`:advice.kind==='resist'?`むらさきの ${advice.holes.map(h=>holeNumber(h,node.turn)).join('・')}ばんで ねばろう。 かてる てでは ないよ。`:'ひかる てを ためしてみよう。';ui.msg.set('ひかる あなを おしてね。');if(winning&&advice.holes.length>=2){const requested=path;let cached=ranksByPath.get(requested);if(!cached){cached={};cached.promise=rankWinningHints(node.board,certifiedHintActions(node.board,advice.holes),lessonHintTable).then(r=>{cached.result=r;return r});ranksByPath.set(requested,cached)}cached.promise.then(r=>{if(!active(token)||busy||done||!marked||path!==requested||!r)return;render();copy.textContent=`みどりの ${advice.holes.map(h=>holeNumber(h,node.turn)).join('・')}ばんが かてる てだよ。`+recommendedCopy(recommendedHoles(r))})}}));
  }else{
   ui.msg.set(messageText||'あいての ばん。 どの てが くるかな？');copy.textContent=node.win===1?'あいての てを えらんで ためせるよ。 まちがえたら、かてる みちが きみに うつるよ。':'いまは、あいてが どの てを えらんでも、きみの かてる みちが のこるよ。';
   const ms=moves(node.board).filter(m=>openingLessonNext(data,path,m.hole,learner));for(const m of ms){const b=button(`${holeNumber(m.hole,node.turn)}ばん`,()=>void playLesson(m.hole,true));b.dataset.reply=m.hole+1;reply.append(b)}
   const pool=node.wins.length?ms.filter(m=>node.wins.includes(m.hole)):ms;controls.append(button('あいてに おまかせ',()=>void playLesson(pool[Math.floor(Math.random()*pool.length)].hole,true),'primary-action'));
  }
 }
 async function playLesson(h,opponent=false,scripted=false){
  if(!active(token)||busy||done)return;const node=openingLessonNode(data,path,learner);if(!node||node.boundary||node.turn!==Number(opponent))return;
  const next=openingLessonNext(data,path,h,learner);if(!next)return stop();const plan=planMove(node.board,node.turn,goals,h),advice=choices(node),correct=opponent||advice.holes.includes(h);busy=true;marked=false;render();controls.replaceChildren();reply.replaceChildren();ui.msg.set(`${opponent?'あいて':'きみ'}が ${holeNumber(h,node.turn)}ばんから ${node.board[h]}こ くばるよ…`,false,'think');
  if(!await ui.board.animate(plan,()=>active(token)))return;
  if(!correct){busy=false;marked=true;last=-1;source=-1;view(advice.kind==='win'?'おしい！ この てだと かてる みちを のがすよ。 もういちど！':'この てより、あいての かてる てを すくなく できるよ。 もういちど！');return}
  path=next.path;goals=plan.goals;last=plan.frames.at(-1).to;source=plan.source;busy=false;if(!opponent)accepted++;
  if(scripted){render();return}
  if(opponent)view(next.node.turn===0&&next.node.win===1?'チャンス！ いまは かてる てが あるよ。':plan.kind==='again'?'あいては ゴール！ もういっかい だよ。':null);
  else{tone([659,880],.09);view(advice.kind==='win'?(plan.kind==='again'?'いい て！ もういっかい！':'いい て！ かてる みちを つづけたね。'):advice.kind==='resist'?'ねばる てを えらべたね。':'もういっかい！ つぎの てを えらぼう。')}
 }
 function complete(node){
  done=true;busy=false;marked=false;render();controls.replaceChildren();reply.replaceChildren();
  const earned=accepted>0&&earnPractice(`opening4:${learner}`,ui.msg.node);if(earned)showStickerReward(ui.msg.node,`opening${learner}`,'はじめの れんしゅう クリア！');ui.msg.set(earned?'やったね！ はじめの れんしゅう クリア！ ★1こ ゲット！':'ここまで できたね！',true);tone([523,659,784,1047],.1);celebration(ui.msg.node);
  copy.textContent=node.learnerWin?'ここまで かてる みちを つづけたね。 まだ たいせんの とちゅうだよ。':'ここまで ねばれたね。 まだ かてる ては ないよ。 あいての まちがいを まって、つづけよう。';copy.append(document.createTextNode(' この れんしゅうは、はじめの 5てまで。'));
  finishBox.append(button('もういちど はじめから',()=>openingPractice(data,learner,scenario,returnTo),'primary-action'),button('べつの れんしゅう',openingMenu));if(terminal(node.board)===null)finishBox.append(button('ここから あそぶ！',()=>startGame(2,4,{turn:learner-1,source:learner===1?'first':'second',returnTo:()=>openingPractice(data,learner,scenario,returnTo),snapshot:{board:node.board,turn:node.turn,goals:goals.slice()}}),'review-button'));
 }
 if(scenario&&learner===2){if(!data.firstTurns.some(x=>x.path===scenario))return stop();void(async()=>{render();for(const digit of scenario){if(!active(token))return;await playLesson(Number(digit)-1,true,true);if(!active(token)||done)return}view()})()}else view();
}
function noteMenu(solved=false){
 enter('notebook');const panel=el('section','practice-panel'),notes=solved?progress.notesArchive:progress.notes;root.append(heading('みなおし ノート',practiceMenu),panel);
 const tabs=el('div','quiz-levels note-filters');for(const [value,label] of [[false,'まだの もんだい'],[true,'できた もんだい']]){const b=button(label,()=>noteMenu(value));b.dataset.noteFilter=value?'solved':'pending';b.setAttribute('aria-pressed',String(solved===value));tabs.append(b)}panel.append(el('p','','まえに のがした いい てを、もういちど さがそう。'),practiceRewardCopy(),tabs,el('h2','',`${notes.length}もん あるよ`));
 if(!notes.length){panel.append(el('p','',solved?'できた もんだいは ここに のこるよ。':'いまは 0もん。 あそびながら あつめよう！'),button('あそぶ',()=>quickPlay(()=>noteMenu(solved)),'primary-action'));return}
 for(const [i,n] of notes.entries()){const b=button(`${i+1}もんめ・たま ${n.board.reduce((a,b)=>a+b,0)}こ`,()=>notePuzzle(n,solved),'note-item');b.dataset.noteIndex=i;panel.append(b)}
}
async function notePuzzle(note,solved=false){
 const returnTo=()=>noteMenu(solved),token=enter('note-puzzle'),p=note.board;root.append(heading('みなおし ノート',returnTo),el('p','lesson-copy','いい てを たしかめているよ…'));const a=await kidActions(p,table).catch(()=>[]);if(!active(token))return;const proof=notebookEvidence(p,a,note.hole);
 if(!proof){root.replaceChildren(heading('みなおし ノート',returnTo),add(el('section','practice-panel'),el('p','','いまは こたえを たしかめられないよ。 ノートに のこしておくね。'),button('もういっかい',()=>notePuzzle(note,solved)),button('ノートへ',returnTo)));return}
 root.replaceChildren();let done=false,marked=false,recommended=[],ranking=null;const ui=boardShell('みなおし ノート',returnTo,{...opponents[0],name:'あいて'},h=>{if(done||h>5||!p[h])return;if(proof.wins.includes(h)){done=true;const earned=earnPractice('note:'+p.join(','),ui.msg.node);forgetMistake(progress,p);persist();render();ui.msg.set(earned?'せいかい！ ★1こ ゲット！「できた もんだい」に のこしたよ！':'せいかい！ もういちど たしかめられたね！',true);tone([523,659,784],.12);celebration(ui.msg.node);controls.classList.add('note-finish');const next=solved?null:progress.notes[0];const back=button('ノートへ もどる',()=>noteMenu(!next),next?'note-return':'primary-action');controls.replaceChildren(...(next?[button('つぎの もんだいへ',()=>notePuzzle(next),'primary-action'),back]:[back]));return}ui.msg.set(a.some(x=>x.hole===h&&x.value===0)?'おしい！ ほかの てを さがそう。':'その ては まだ たしかめられないよ。',false,'think')});
 const controls=el('div','actions-row');controls.append(button('ヒント',()=>{marked=true;render();const hintMessage=ui.msg.node.textContent;ranking??=rankWinningHints(p,a,table);ranking.then(r=>{if(!active(token)||done||!r)return;recommended=recommendedHoles(r);render();if(ui.msg.node.textContent===hintMessage)ui.msg.set('ひかる ところは どれも かてるよ。'+recommendedCopy(recommended))})}),button('あとで',returnTo));ui.section.append(el('p','lesson-copy','ちゃいろの わくは、まえに えらんだ てだよ。'),practiceRewardCopy(),controls);ui.top.set(false);ui.bottom.set(true);ui.msg.set('どこから くばると かてるかな？',false,'think');function render(){ui.board.render(fixedRing(p,0),{enabled:done?[]:moves(p).map(m=>m.hole),marks:marked&&!done?proof.wins:[],recommended:marked&&!done?recommended:[],last:note.hole})}render();
}
function lesson(i,returnTo=practiceMenu){
 const token=enter('lesson'),l=LESSONS[i],predict=i===1||i===2;let busy=false,done=false;const plan=planMove(l.board,0,[0,0],l.hole),target=plan.frames.at(-1).to;
 const ui=boardShell(l.title,returnTo,opponents[0],h=>{if(busy)return;if(done){ui.msg.set(i===3?'ぜんぶ できたね！ つぎの あそびを えらぼう。':'できたね！ つぎへ すすもう。',true);return}if(h===l.hole||predict&&h===target){void go();return}ui.msg.set(predict?'おしい！ ひかる あなか、さいごに はいる ゴールを おしてね。':'ひかっている あなを おしてね。',false,'think');render()});
 const bar=el('div','lesson-progress');for(let j=0;j<LESSONS.length;j++)bar.append(el('span',j<=i?'done':''));ui.section.insertBefore(bar,ui.top.node);
 const copy=el('p','lesson-copy',`${holeNumber(l.hole)}ばんから。 `+l.instruction+(predict?' ひかる あなでも、ゴールでも いいよ。':'')),answers=el('div','actions-row');ui.section.append(copy,practiceRewardCopy(),answers,speedControl());ui.top.set(false);ui.bottom.set(true);ui.msg.set('まめと いっしょに やってみよう。');
 function render(){ui.board.render(fixedRing(l.board,0),{enabled:[l.hole],marks:[l.hole],inspect:true,touchGoals:true,guess:predict})}render();
 async function go(){
  if(!active(token)||busy||done)return;busy=true;answers.replaceChildren();copy.textContent='たまが どこへ いくか みてね。';if(!await ui.board.animate(plan,()=>active(token)))return;done=true;busy=false;ui.board.render(plan.frames.at(-1).ring,{last:target,inspect:true,touchGoals:true});ui.top.set(false,plan.kind==='end'?'おしまい':null);ui.bottom.set(plan.kind==='again',plan.kind==='end'?'かち！':null);
  const before=progress.badges.includes('lesson'),earned=earnPractice('lesson:'+i,ui.msg.node);ui.msg.set(l.success+(earned?' ★1こ ゲット！':''),true);tone([620,820]);copy.textContent=i===3?'ぜんぶ できたね！':'つぎへ すすもう。';if(!before&&progress.badges.includes('lesson'))showStickerReward(ui.msg.node,'lesson','あそびかた クリア！');
  if(i===3)answers.append(button('あそぶ！',()=>setup(false,false,()=>lesson(i,returnTo)),'primary-action'),button('クイズへ',()=>puzzleMenu(1,false,()=>lesson(i,returnTo))));else answers.append(button('つぎへ',()=>lesson(i+1,returnTo),'primary-action'));
 }
}
async function readPuzzles(){if(!puzzleList){const res=await fetch('./content/kids-puzzles.json',{credentials:'omit'});if(!res.ok)throw Error('content');puzzleList=(await res.json()).puzzles}return puzzleList}
const quizLevelName=level=>['やさしい','ふつう','むずかしい'][level-1];
const quizNumber=index=>puzzleList.slice(0,index+1).filter(q=>q.level===puzzleList[index].level).length;
async function puzzleMenu(level=1,only=false,returnTo=practiceMenu){
 const token=enter('quiz-list'),panel=el('section','practice-panel');root.append(heading('かてる て クイズ',returnTo),panel);panel.append(el('p','','もんだいを よんでいるよ…'));
 try{const list=await readPuzzles();if(!active(token))return;panel.replaceChildren(practiceRewardCopy());const levels=el('div','quiz-levels');for(const [i,label] of ['やさしい','ふつう','むずかしい'].entries()){const b=button(label,()=>puzzleMenu(i+1,only,returnTo));b.dataset.quizLevel=i+1;b.setAttribute('aria-pressed',String(level===i+1));levels.append(b)}
  const filter=button('まだの もんだいだけ',()=>puzzleMenu(level,!only,returnTo),'quiz-filter');filter.dataset.quizFilter='unsolved';filter.setAttribute('aria-pressed',String(only));const all=list.map((q,i)=>({q,i})).filter(x=>x.q.level===level),visible=all.filter(x=>!only||!progress.badges.includes('puzzle:'+x.q.id));
  panel.append(levels,filter,el('p','quiz-progress',`${all.length}もんの うち ${all.filter(x=>progress.badges.includes('puzzle:'+x.q.id)).length}もん できたよ。`));const grid=el('div','question-grid quiz-question-grid');for(const {q,i} of visible){const solved=progress.badges.includes('puzzle:'+q.id),b=add(button('',()=>puzzle(i,false,level,()=>puzzleMenu(level,only,returnTo),only),'question-number'),el('strong','',`${quizNumber(i)}もんめ`),el('small','',solved?'せいかい':'まだ'));b.setAttribute('aria-label',`${quizLevelName(level)} ${quizNumber(i)}もんめ・${solved?'せいかい':'まだ'}`);b.dataset.puzzleIndex=i;b.dataset.solved=String(solved);grid.append(b)}if(!visible.length)grid.append(el('p','','この だんは ぜんぶ できたね！「まだの もんだいだけ」を おすと、ぜんぶ みられるよ。'));panel.append(grid);
 }catch{if(active(token))panel.replaceChildren(el('p','','いまは もんだいを よめないよ。'),button('もういっかい',()=>puzzleMenu(level,only,returnTo)))}
}
// The old signature remains for saved links; daily no longer creates a separate activity.
async function puzzle(index=null,daily=false,level=null,returnTo=practiceMenu,only=false){
 if(index===null)return puzzleMenu(level||1,only,returnTo);
 const token=enter('puzzle');root.append(heading('かてる て クイズ',returnTo),el('p','lesson-copy','もんだいを よんでいるよ…'));
 try{
  const list=await readPuzzles();if(!active(token))return;puzzleIndex=Math.max(0,Math.min(list.length-1,index));const current=puzzleIndex,q=list[current],values=await smallTable.actions(q.board);if(!active(token))return;const h=confirmedHints(values);if(h.unknown||!h.wins.length)throw Error('table');root.replaceChildren();let done=false,busy=false,marked=false,recommended=[],ranking=null;
  const ui=boardShell(`${quizLevelName(q.level)} クイズ ${quizNumber(current)}もんめ`,returnTo,opponents[0],answer),actions=el('div','actions-row'),nav=el('div','exercise-navigation'),hint=button('ヒント',()=>{marked=true;render();ui.msg.set('ひかる ところを ためしてね。');const hintMessage=ui.msg.node.textContent;ranking??=rankWinningHints(q.board,values,smallTable);ranking.then(r=>{if(!active(token)||done||busy||!r)return;recommended=recommendedHoles(r);render();if(ui.msg.node.textContent===hintMessage)ui.msg.set('ひかる ところは どれも かてるよ。'+recommendedCopy(recommended))})}),previous=button('まえの もんだい',()=>go(-1)),next=button('つぎの もんだい',()=>go(1));
  function neighbor(direction){for(let i=current+direction;i>=0&&i<list.length;i+=direction)if(list[i].level===q.level&&(!only||!progress.badges.includes('puzzle:'+list[i].id)))return i;return null}
  function updateNav(){previous.disabled=neighbor(-1)===null;next.disabled=neighbor(1)===null}
  function go(direction){const i=neighbor(direction);if(i!==null)puzzle(i,false,q.level,returnTo,only)}
  const listButton=button('もんだいの いちらん',returnTo);nav.append(previous,next,listButton);actions.append(hint);ui.section.append(practiceRewardCopy(),actions,nav,speedControl());ui.top.set(false);ui.bottom.set(true);updateNav();
  function render(){ui.board.render(fixedRing(q.board,0),{enabled:done||busy?[]:values.map(a=>a.hole),marks:marked&&!done?h.wins:[],recommended:marked&&!done?recommended:[]})}
  async function answer(slot){
   if(done||busy||slot>5||!q.board[slot])return;const action=values.find(a=>a.hole===slot);if(action?.value!==1){ui.msg.set('おしい！ ほかの ところも ためしてね。');answerActions(actions,next,{correct:false,retry:()=>puzzle(current,false,q.level,returnTo,only),secondary:[hint]});return}busy=true;hint.disabled=true;ui.msg.set('いい てだね！');const plan=planMove(q.board,0,[0,0],slot);if(!await ui.board.animate(plan,()=>active(token)))return;done=true;busy=false;
   const earned=earnPractice('puzzle:'+q.id,ui.msg.node);if(earned)showStickerReward(ui.msg.node,'puzzle','せいかい！');ui.msg.set(earned?'せいかい！ ★1こ ゲット！':'せいかい！ よく できたね！',true);tone([523,659,784],.12);celebration(ui.msg.node);updateNav();answerActions(actions,next,{correct:true,finishButton:listButton,secondary:[button('この ての さきを みる',()=>puzzleContinuation(q,slot,()=>puzzle(current,false,q.level,returnTo,only)),'quiz-continuation-button')]});
  }
  ui.msg.set('どこから くばると かてるかな？');render();
 }catch{if(!active(token))return;root.replaceChildren(heading('かてる て クイズ',returnTo),add(el('section','practice-panel'),el('p','','いまは クイズの こたえを たしかめられないよ。'),button('もういっかい',()=>puzzle(index,false,level,returnTo,only),'primary-action')))}
}
// Every edge of this demonstration is checked against the bundled answer table.
// Opponent replies are selectable; seeing one route is not called a proof of all routes.
function puzzleContinuation(question,firstHole,returnTo){
 const token=enter('quiz-continuation'),initial=planMove(question.board,0,[0,0],firstHole);let state={board:initial.board,turn:initial.turn,goals:initial.goals,winner:initial.winner},busy=false,values=[],marked=false,recommended=[],ranking=null;
 const ui=boardShell('せいかいの さきを みよう',returnTo,opponents[0],h=>{if(!busy&&state.turn===0)void play(h)}),actions=el('div','actions-row'),replies=el('div','opening-replies'),note=el('p','continuation-note');
 ui.section.append(note,actions,replies,button('はじめの こたえから',()=>puzzleContinuation(question,firstHole,returnTo)),button('もんだいへ もどる',returnTo),speedControl());
 function render(){ui.board.render(fixedRing(state.board,state.turn,state.goals),{enabled:!busy&&state.winner===null&&state.turn===0?moves(state.board).map(m=>m.hole):[],marks:marked&&state.turn===0?values.filter(a=>a.value===1).map(a=>a.hole):[],recommended:marked&&state.turn===0?recommended:[]});ui.top.set(state.winner===null&&state.turn===1);ui.bottom.set(state.winner===null&&state.turn===0);if(state.winner!==null){ui.bottom.mood(state.winner===0?'joy':'oops');ui.top.mood(state.winner===1?'joy':'oops')}}
 async function view(){
  if(!active(token))return;busy=true;render();actions.replaceChildren();replies.replaceChildren();
  if(state.winner!==null){busy=false;render();ui.msg.set(state.winner===0?'きみの かち！ かてる てを つづけられたね。':'あいての かち。 もとの もんだいに もどろう。',state.winner===0);note.textContent='ここでは ごほうびは ふえないよ。 べつの あいての ても ためせるよ。';return}
  values=await smallTable.actions(state.board).catch(()=>[]);if(!active(token))return;
  if(values.length!==moves(state.board).length||values.some(a=>a.value!==0&&a.value!==1)){ui.msg.set('ここから さきは、こたえを たしかめられないよ。 もんだいに もどろう。',false,'think');return}
  if(state.turn===0&&!values.some(a=>a.value===1)||state.turn===1&&values.some(a=>a.value===1)){ui.msg.set('こたえが あわないので、ここで おしまいに するね。',false,'think');return}
  busy=false;render();
  if(state.turn===0){ui.msg.set('きみの ばん。 かてる てを つづけよう！',false,'think');note.textContent='みどりは かてる て。 どの あいての ての あとでも、かてる てが のこることを こたえで たしかめているよ。';actions.append(button('ヒント',()=>{marked=true;render();const requested=state,hintMessage=ui.msg.node.textContent;ranking??=rankWinningHints(state.board,values,smallTable);ranking.then(r=>{if(!active(token)||busy||state!==requested||!r)return;recommended=recommendedHoles(r);render();if(ui.msg.node.textContent===hintMessage)ui.msg.set('ひかる ところは どれも かてるよ。'+recommendedCopy(recommended))})}))}
  else{ui.msg.set('あいての ばん。 どの てを ためす？',false,'think');note.textContent='あいての てを えらんで みよう。 これは ひとつの すすみかただよ。 べつの ても ためせるよ。';for(const a of values){const b=button(`${holeNumber(a.hole,state.turn)}ばん`,()=>void play(a.hole));b.dataset.continuationReply=a.hole;replies.append(b)}actions.append(button('あいてに おまかせ',()=>void play(values[0].hole),'primary-action'))}
 }
 async function play(h){
  if(busy||!active(token)||state.winner!==null)return;const a=values.find(x=>x.hole===h);if(!a)return;if(state.turn===0&&a.value!==1){marked=true;render();ui.msg.set('その てだと、かてる みちを のがすよ。 みどりの てを ためそう。',false,'think');return}
  busy=true;const name=state.turn===0?'きみ':'あいて',plan=planMove(state.board,state.turn,state.goals,h);ui.msg.set(`${name}が ${holeNumber(h,state.turn)}ばんから くばるよ。`,false,'think');if(!await ui.board.animate(plan,()=>active(token)))return;state={board:plan.board,turn:plan.turn,goals:plan.goals,winner:plan.winner};marked=false;recommended=[];ranking=null;await view();
 }
 void view();
}
function stickerArt(id,earned=true){const art=el('span',`sticker-art${earned?'':' unearned'}`);art.innerHTML=stickerSVG(id);return art}
function showStickerReward(node,id,label){const wrap=add(el('div','sticker-reward'),stickerArt(id),add(el('div'),el('strong','','シールを もらった！'),el('p','',label)));wrap.setAttribute('role','status');node.parentElement.append(wrap)}
function stickerSetup({level=null,turn=null,challenge=false}={},returnTo=stickerBook){if(level!==null)selected=level;if(turn!==null)sideChoice=turn===0?'first':'second';size=4;setup(false,challenge,returnTo)}
function stickerTile(id,label,earned,how,fn,record='',cls='badge-tile'){const b=button('',fn,`${cls}${earned?' earned':''}`);b.dataset.stickerId=id;add(b,stickerArt(id,earned),add(el('span','sticker-copy'),el('strong','',label),record?el('small','sticker-record',record):el('span'),el('small','sticker-how',earned?'ゲット！ もういちど あそぶ':how)));return b}
function stickerBook(returnTo=home){
 const reopen=()=>stickerBook(returnTo);
 enter('stickers');const cards=el('div','tip-grid');for(const tip of TIPS){const earned=progress.badges.includes(`tip48:${tip.id}`);const b=stickerTile(tip.id,tip.title,earned,'4こずつの こつを れんしゅう',()=>tipPlay(tip,0,reopen),'','tip-card');b.dataset.tip=tip.id;cards.append(b)}
 const extras=el('div','badge-grid');for(let i=0;i<opponents.length;i++){const c=opponents[i];if(i===3&&!metTeacher()){const tile=button('',()=>stickerSetup({level:2},reopen),'badge-tile');tile.dataset.stickerId='friend3';tile.append(secretArt(),add(el('span','sticker-copy'),el('strong','',secretName()),el('small','','こはくに かつと あえるよ')));extras.append(tile);continue}extras.append(stickerTile(`friend${i}`,c.name,progress.wins[i]>0,`${c.name}に 1かい かつ`,()=>stickerSetup({level:i},reopen),`かった ${progress.wins[i]}かい`))}
 const sideTiles=el('div','side-records');for(const [i,label] of ['さきから かてた！','あとから でも かてた！'].entries())sideTiles.append(stickerTile(i===0?'first':'second',label,progress.sideWins[i]>0,`${i===0?'さき':'あと'}から はじめて かつ`,()=>stickerSetup({turn:i},reopen),`${progress.sideWins[i]}かい`));
 const challenges=el('div','challenge-records');for(const [i,label] of ['さきから','あとから'].entries())challenges.append(stickerTile(`challenge${i}`,label,progress.challengeWins[i]>0,'ヒントなしで 1かい かつ',()=>stickerSetup({turn:i,challenge:true},reopen),`${progress.challengeWins[i]}かい かてた`));
 const practice=el('div','badge-grid'),badges=progress.badges;
 for(const [id,label,earned,how,fn] of [['lesson','あそびかた',badges.includes('lesson'),'4つの ステップを クリア',()=>lesson(0,reopen)],['puzzle','クイズ',badges.some(x=>x.startsWith('puzzle:')),'クイズを クリア',()=>puzzle(null,false,null,reopen)],['opening1','さきの はじめ',badges.includes('opening4:1'),'はじめの れんしゅうを クリア',()=>openingMenu(1,reopen)],['opening2','あとの はじめ',badges.includes('opening4:2'),'はじめの れんしゅうを クリア',()=>openingMenu(2,reopen)]])practice.append(stickerTile(id,label,earned,how,fn,id==='puzzle'?`${badges.filter(x=>x.startsWith('puzzle:')).length}もん`:'') );
 root.append(heading('シールちょう',returnTo),add(el('section','sticker-strip'),mascot(KID_GUIDE,false,'joy'),add(el('div'),el('h2','','こつ カード'),el('p','','4こずつで かつ こつを あつめよう！'))),cards,el('h2','collection-title','ともだちの シール'),extras,el('h2','collection-title','ばんの シール'),sideTiles,el('h2','collection-title','ヒントなしの ちょうせん'),challenges,el('h2','collection-title','れんしゅうの シール'),practice);
}
let tipContent=null;
async function readTips(){if(!tipContent){const r=await fetch('./content/kids-tips.json',{credentials:'omit'});if(!r.ok)throw Error('content');tipContent=await r.json()}return tipContent}
async function tipMenu(returnTo=practiceMenu){
 const reopen=()=>tipMenu(returnTo);
 const token=enter('tips'),panel=el('section','tip-study-grid');root.append(heading('こつ カード',returnTo),practiceRewardCopy(),el('p','lesson-copy','すきな こつを えらぼう。 8もん ぜんぶ できると、シールを もらえるよ。'),panel);
 try{const data=await readTips();if(!active(token))return;
  for(const tip of TIPS){const total=data.cards[tip.id].length,solved=progress.tipProgress[tip.id],next=Array.from({length:total},(_,i)=>i).find(i=>!solved.includes(i))??0;
   const action=homeCard(stickerArt(tip.id,progress.badges.includes('tip48:'+tip.id)),tip.title,`${total}もんの うち ${solved.length}もん できたよ`,()=>tipPlay(tip,next,reopen,reopen));action.dataset.tip=tip.id;
   const card=add(el('section','tip-study-card'),action,el('p','tip-progress',solved.length===total?'ぜんぶ できた！ どの もんだいも あそべるよ。':'すきな ばんごうから やってみよう。')),numbers=el('div','tip-question-list');
   for(let i=0;i<total;i++){const b=button(`${i+1}${solved.includes(i)?' ✓':''}`,()=>tipPlay(tip,i,reopen,reopen));b.dataset.tipQuestion=`${tip.id}:${i}`;b.setAttribute('aria-label',`${i+1}もんめ・${solved.includes(i)?'せいかい':'まだ'}`);numbers.append(b)}card.append(numbers);panel.append(card);
  }
 }catch{if(active(token))panel.append(el('p','','いまは こつを よめないよ。'),button('もういっかい',reopen))}
}

async function tipPlay(tip,index=0,returnTo=tipMenu,listTo=null){
 const goList=listTo||(()=>tipMenu(()=>tipPlay(tip,index,returnTo,listTo)));
 const token=enter('tip');root.append(heading(tip.title,returnTo));
 try{await readTips();if(!active(token))return;
 const q=tipQuestion(tipContent,tip.id,index);if(!q)throw Error('question');const board=q.board,wins=q.wins,total=tipContent.cards[tip.id].length;root.replaceChildren();let busy=false,done=false,marked=false,experience=null,recommended=[],ranking=null;
 const ui=boardShell(tip.title,returnTo,opponents[0],chooseTip),actions=el('div','actions-row'),note=el('p','tip-experience');note.hidden=true;note.setAttribute('role','status');
 const context=q.source==='opening_tree.tsv'?(q.path?`ここまでの て：${pathLabel(openingPathNumbers(q.path))}`:'4こずつの はじめの ばん'):'4こずつの あそびで でた ばん。 ゴールは この てで はいる かずだけ かぞえるよ。';
 const field=add(el('div','review-field'),ui.section.querySelector('.game-top'),ui.top.node,ui.board.node,ui.bottom.node);
 const nav=el('div','exercise-navigation'),previous=button('まえの もんだい',()=>tipPlay(tip,index-1,returnTo,listTo)),next=button('つぎの もんだい',()=>tipPlay(tip,index+1,returnTo,listTo));previous.disabled=index===0;next.disabled=index+1===total;const listButton=button('こつの いちらん',goList);nav.append(previous,next,listButton);
 const info=add(el('div','review-info'),el('p','lesson-copy',`${total}もんの うち ${index+1}もんめ。 ${context}`),ui.msg.node.parentElement,note,actions,nav,practiceRewardCopy(),speedControl());
 ui.section.classList.add('review-shell','tip-shell');ui.section.replaceChildren(field,info);
 const retry=()=>tipPlay(tip,index,returnTo,listTo);
 const retryButton=()=>button('やりなおす',retry,'primary-action tip-retry');
 function faces(turn,winner=null,again=false){ui.bottom.set(winner===null&&turn===0,winner===null?null:'おしまい');ui.top.set(winner===null&&turn===1,winner===null?null:'おしまい');ui.bottom.mood(winner===null?(turn===0?(again?'joy':'think'):'happy'):(winner===0?'joy':'oops'));ui.top.mood(winner===null?(turn===1?(again?'joy':'think'):'happy'):(winner===1?'joy':'oops'))}
 function render(){ui.board.render(fixedRing(board,0,q.goals),{enabled:busy||done?[]:moves(board).map(m=>m.hole),marks:marked?wins:[],recommended:marked&&!done&&!busy?recommended:[]});faces(0)}
 function renderExperience(enabled=false){const p=experience;ui.board.render(fixedRing(p.board,p.turn,p.goals),{enabled:enabled&&p.turn===0?moves(p.board).map(m=>m.hole):[]});faces(p.turn,p.winner,p.again)}
 async function chooseTip(h){
  if(experience){if(experience.phase==='play'&&!busy&&experience.turn===0&&moves(experience.board).some(m=>m.hole===h)){busy=true;await experienceMove(h)}return}
  if(done||busy||h>5||!board[h])return;
  busy=true;const plan=planMove(board,0,q.goals,h);if(!await ui.board.animate(plan,()=>active(token)))return;
  if(wins.includes(h)){done=true;const was=progress.badges.includes('tip48:'+tip.id),earned=earnPractice(`tipq:${tip.id}:${index}`,ui.msg.node),complete=progress.badges.includes('tip48:'+tip.id);ui.msg.set('せいかい！ '+tip.summary+(earned?' ★1こ ゲット！':''),true);tone([523,659,784,1047],.1);if(!was&&complete){showStickerReward(ui.msg.node,tip.id,tip.title);celebration(ui.msg.node)}if(!was&&complete)next.disabled=true;const secondary=complete?[]:[el('p','tip-progress',`${total}もんの うち ${progress.tipProgress[tip.id].length}もん できたよ！`)];answerActions(actions,next,{correct:true,finishLabel:complete?'シールちょうへ':'こつの いちらん',finish:complete?()=>stickerBook(retry):goList,finishButton:complete?null:listButton,secondary});return}
  // q.wins is the complete certified winning set in the supplied analysis.
  // Keep the actual post-move board. The child chooses whether to explore or retry.
  experience={board:plan.board,turn:plan.turn,goals:plan.goals,winner:plan.winner,again:plan.kind==='again',phase:'offer',path:typeof q.path==='string'?q.path+String(h+1):null,opening:null,learner:null};
  renderExperience();note.hidden=false;note.textContent=moveComment('きみ',{board,hole:h},plan);
  ui.msg.set('おしい！ '+tip.summary+' この ての さきを ためしてみる？',false,'oops');
  answerActions(actions,next,{correct:false,retry,retryClass:'tip-retry',secondary:[button('この ての さきを ためす',beginExperience,'tip-continue')]});busy=false;
 }
 async function beginExperience(){
  if(busy||experience?.phase!=='offer')return;busy=true;experience.phase='play';actions.replaceChildren(retryButton());
  if(experience.path!==null){try{const d=await readOpeningContent();if(!active(token))return;const original=d.nodes[q.path];if(original?.board.join(',')===board.join(',')&&original.wins.map(h=>h-1).join(',')===wins.join(',')){experience.opening=d;experience.learner=original.seat}}catch{} }
  if(active(token))await experienceView();
 }
 function stopExperience(text,mood='think'){experience.phase='end';busy=false;renderExperience();ui.msg.set(text,false,mood);actions.replaceChildren(retryButton());}
 async function experienceView(){
  if(!active(token))return;const p=experience;
  renderExperience();
  if(p.winner!==null){stopExperience(p.winner===1?'あいての かち。 この ての あとは、あいてが かてる てを えらんだよ。 もういちど ためそう！':'きみの かち。 もとの もんだいに もどって たしかめよう。',p.winner===1?'oops':'cheer');return}
  if(p.turn===0){busy=false;renderExperience(true);ui.msg.set(p.again?'もういっかい！ つぎの てを じぶんで えらんでね。':'きみの ばん。 どこから くばる？');return}
  busy=true;ui.msg.set('あいての いい てを さがしているよ…',false,'think');
  const reply=await tipCertifiedReply(p.board,table,p.opening,p.path,p.learner);if(!active(token)||experience!==p)return;
  if(!reply){stopExperience('ここから さきの いい ては まだ わからないよ。 もとの もんだいに もどろう。');return}
  // Give the learner time to see which numbered hole the opponent chose.
  ui.board.render(fixedRing(p.board,p.turn,p.goals),{source:fixedSlot(reply.hole,p.turn)});ui.msg.set(`あいては ${holeNumber(reply.hole,p.turn)}ばんから。 かてる てだよ！`,false,'think');
  await wait(reduceMotion.matches||progress.speed==='instant'?0:500);if(active(token)&&experience===p)await experienceMove(reply.hole);
 }
 async function experienceMove(h){
  const p=experience,plan=planMove(p.board,p.turn,p.goals,h),name=p.turn===0?'きみ':'あいて';busy=true;
  ui.msg.set(`${name}が ${p.board[h]}こ くばるよ…`,false,'think');faces(p.turn);
  if(!await ui.board.animate(plan,()=>active(token)&&experience===p))return;
  note.textContent=(p.turn===1?'あいての かてる て： ':'')+moveComment(name,{board:p.board,hole:h},plan);
  experience={...p,board:plan.board,turn:plan.turn,goals:plan.goals,winner:plan.winner,again:plan.kind==='again',path:p.path===null?null:p.path+String(h+1)};
  await experienceView();
 }
 actions.append(button('ヒント',()=>{if(!busy&&!done&&!experience){marked=true;render();const hintMessage=ui.msg.node.textContent;ranking??=rankWinningHints(board,certifiedHintActions(board,wins),table);ranking.then(r=>{if(!active(token)||busy||done||experience||!r)return;recommended=recommendedHoles(r);render();if(ui.msg.node.textContent===hintMessage)ui.msg.set('ひかる ところは どれも かてるよ。'+recommendedCopy(recommended))})}}));ui.msg.set(tip.id==='start4'&&q.path&&q.path.length>1?'あいての ての あと。 かてる てを さがそう！':tip.question,false,'think');render();
 }catch{if(active(token))root.append(el('p','lesson-copy','いまは こつを よめないよ。'),button('もういっかい',()=>tipPlay(tip,index,returnTo,listTo)))}
}
function stoneSample(v){const x=el('span','stone-swatch');x.dataset.previewStone=v;for(let i=0;i<3;i++)x.append(el('span','marble'));return x}
// The same palette rules drive the shop, the dress-up choices and the real board.
function boardSample(v){const x=el('span','board-swatch');x.dataset.previewBoard=v;for(let i=0;i<14;i++){const pit=el('i',i===0||i===13?'sample-goal':'');x.append(pit)}return x}
function setSample(item){const x=add(el('span','set-swatch'),boardSample(item.boardTheme),stoneSample(item.stoneTheme));x.setAttribute('aria-hidden','true');return x}
function homeIllustration(id){const x=el('span','home-illustration');x.dataset.homeArt=id;if(id==='shop')x.append(setSample(SHOP_ITEMS.find(x=>x.kind==='set')));else x.append(stickerArt(id==='daily'?'daily':'lesson'));return x}
function foodArt(id){const w=el('span','food-art');w.innerHTML=foodSVG(id);return w}
const growthNames=GROWTH_NAMES;
const foodLabel=id=>SHOP_ITEMS.find(x=>x.id===id)?.label||'';
function growthCopy(id=progress.avatar){const points=progress.growth[id],stage=growthStage(points),next=GROWTH_THRESHOLDS[stage+1];return `${growthNames[stage]} ／ そだつ ちから ${points} / ${GROWTH_MAX}${next===undefined?'・さいこう！':`（つぎまで ${next-points}）`}`}
function backgroundArt(id){const x=el('span','background-art');x.dataset.backgroundArt=id;x.setAttribute('aria-hidden','true');return x}
function collection(){
 enter('collection');const have=availableAvatars(progress);root.append(heading('なかまの ずかん'),el('p','lesson-copy',`${AVATAR_IDS.length}の うち ${have.length}の なかまが いるよ。 えらんで いっしょに あそぼう！`),add(el('div','collection-actions'),button('なかよし・そだてる',friendship,'primary-action'),button('きせかえへ',()=>dressUp(collection)),button('ショップへ',()=>shop('all',collection))));
 const grid=el('section','collection-grid');for(const id of AVATAR_IDS){const c=KID_AVATARS[id],unlocked=have.includes(id),item=SHOP_ITEMS.find(x=>x.id===id),stage=appearanceStage(progress,id);const card=add(el('article',`collection-item${unlocked?'':' locked'}`),mascot({...c,stage}),el('strong','',c.label),el('small','',unlocked?growthNames[stage]:item.gift?publicCondition(item):`ショップで ★ ${item.price}こ`));card.dataset.companion=id;card.append(button(unlocked?'この なかまを みる':item.gift?'もらいかた':'ショップへ',()=>unlocked?friendship(id):item.gift?companionGoal(item):shop('companion',collection)));if(unlocked&&id===progress.avatar)card.append(el('small','current-companion','いまの じぶん'));grid.append(card)}root.append(grid);
}
function companionGoal(item){if(item.requires==='tips')tipMenu(collection);else if(item.requires==='quiz')puzzleMenu(1,false,collection);else{selected=3;setup(false,false,collection)}}
function friendship(id=progress.avatar,returnTo=collection){
 enter('friendship');if(!availableAvatars(progress).includes(id))return returnTo();const c=KID_AVATARS[id],memory=progress.memories[id],stage=appearanceStage(progress,id);root.append(heading('なかよし',returnTo));
 const meter=add(el('div','growth-meter'),el('span','growth-meter-fill'));meter.setAttribute('role','progressbar');meter.setAttribute('aria-label','そだつ ちから');meter.setAttribute('aria-valuemin','0');meter.setAttribute('aria-valuemax',String(GROWTH_MAX));meter.setAttribute('aria-valuenow',String(progress.growth[id]));meter.firstChild.style.width=`${100*progress.growth[id]/GROWTH_MAX}%`;
 const panel=add(el('section','friendship-panel'),mascot({...me({...progress,avatar:id}),stage},true,'cheer'),el('h2','',c.label),el('p','',growthCopy(id)),meter,el('p','',`すきな たべもの：${foodLabel(FAVORITE_FOOD[id])}（+1 おまけ）`),foodArt(FAVORITE_FOOD[id]),el('p','friendship-words',memory.games+memory.practice+memory.fed?'いっしょに あそんで くれて うれしいな！':'これから いっしょに あそぼうね！'),add(el('dl','memory-grid'),...[["かった",memory.wins],["れんしゅう",memory.practice],["たべた",memory.fed]].flatMap(([label,n])=>[el('dt','',label),el('dd','',`${n}かい`)])));
 if(progress.growth[id]===GROWTH_MAX){const row=el('div','appearance-options');row.setAttribute('aria-label','すがたの だんを えらぶ');for(const [i,name] of GROWTH_NAMES.entries()){const b=add(button('',()=>{if(setAppearance(progress,id,i)){persist();friendship(id,returnTo)}},'dress-choice'),mascot({...me({...progress,avatar:id}),stage:i}),el('strong','',name));b.dataset.appearanceStage=i;b.setAttribute('aria-pressed',String(i===stage));row.append(b)}panel.append(el('h3','','すきな すがたを えらぼう'),row)}
 if(id===progress.avatar)panel.append(button('たべさせる',()=>feedScreen(()=>friendship(id,returnTo)),'primary-action'));else panel.append(button('この すがたに する',()=>{progress.avatar=id;persist();friendship(id,returnTo)},'primary-action'));
 root.append(panel,el('p','lesson-copy','かつと +2（ちょうせんは +3）。 さいごまで あそぶと +1。 れんしゅうは、はじめての せいかいで ★1こ と そだつ ちから +1。'));
}
function shop(initial='all',returnTo=home){
 enter('shop');let filter=initial;const panel=el('section','shop-grid'),notice=el('p','shop-notice'),tabs=el('div','shop-tabs');notice.setAttribute('role','status');root.append(heading('ショップ',returnTo),notice,el('p','lesson-copy','うえの「つかえる ★」で かえるよ。 おなじ しゅるいの なかで、ほしの すくない じゅんだよ。'),button('たべさせる',()=>feedScreen(()=>shop(filter,returnTo)),'secondary-start'),tabs,panel,button('きせかえへ',()=>dressUp(()=>shop(filter,returnTo)),'secondary-start'));
 const kinds=SHOP_KINDS;
 for(const [id,label] of [['all','ぜんぶ'],...kinds]){const b=button(label,()=>{filter=id;render()},'shop-tab');b.dataset.shopKind=id;tabs.append(b)}
 function render(){
  for(const b of tabs.querySelectorAll('[data-shop-kind]'))b.setAttribute('aria-pressed',String(b.dataset.shopKind===filter));panel.replaceChildren();
  const items=sortedShopItems(filter);let previousKind=null,gifts=false;
  for(const item of items){
   const kind=item.kind,food=kind==='food',have=item.gift?itemUnlocked(progress,item):!food&&progress.owned.includes(item.id),locked=!itemUnlocked(progress,item),art=()=>kind==='set'?setSample(item):food?foodArt(item.id):kind==='companion'?mascot({...KID_AVATARS[item.id],stage:appearanceStage(progress,item.id)}):kind==='background'?backgroundArt(item.id):mascot({...me(),[kind]:item.id});
   if(kind!==previousKind){previousKind=kind;gifts=false;if(filter==='all'){const heading=el('h2','shop-category',kinds.find(x=>x[0]===kind)[1]);heading.dataset.shopCategory=kind;panel.append(heading)}}
   if(item.gift&&!gifts){panel.append(el('h3','shop-category shop-gifts','がんばった きろくで なかまに'));gifts=true}
   const b=button(have?'もっている':item.gift?'きろくで もらう':`★ ${item.price}こで かう`,()=>{if(buyItem(progress,item.id)){persist();render();notice.replaceChildren(el('strong','',`${item.label}を かったよ！`),art());if(food)notice.append(button('たべさせる',()=>feedScreen(()=>shop(filter,returnTo))));tone([523,659,784],.12)}},'shop-buy');b.dataset.buy=item.id;b.disabled=!canBuy(progress,item);
   const condition=publicCondition(item),missing=Math.max(0,item.price-spendableStars(progress));let detail=have?'きせかえで えらべるよ':locked?`${condition}と ${item.gift?'もらえるよ':'かえるよ'}`:food?`もっている ${progress.food[item.id]}こ ／ そだつ ちから +${item.points}`:spendableStars(progress)<item.price?'ほしを あつめよう':kind==='set'?'たま と ばん が もらえるよ':kind==='companion'?'なかまが ふえるよ':'きせかえで つかえるよ';
   if(condition){
    if(item.gift)detail=locked?`${condition}と もらえるよ。 ★は いらないよ。`:'じょうけん クリア！ なかまに なったよ。';
    else if(!have)detail=locked?`${condition}と、★ ${item.price}こで かえるよ。`:missing?`じょうけん クリア！ あと ★ ${missing}こで かえるよ。`:`じょうけん クリア！ ★ ${item.price}こで かえるよ。`;
   }
   const card=add(el('article','shop-item'),art(),el('small','shop-kind',kinds.find(x=>x[0]===kind)[1]),el('strong','',item.label),el('small','',detail),b);card.dataset.shopItem=item.id;card.dataset.itemKind=kind;if(!item.gift)card.dataset.price=String(item.price);if(condition)card.append(el('small','shop-condition',`とくべつ：${condition}（${locked?'まだ':'クリア！'}）`));if(condition&&food&&!locked)card.append(el('small','shop-food-stock',`もっている ${progress.food[item.id]}こ ／ そだつ ちから +${item.points}`));if(condition&&locked&&!item.gift)card.append(el('small','shop-stars-needed',missing?`ほしは あと ★ ${missing}こ ひつようだよ。`:'ほしは たりているよ。'));if(food)card.append(button('たべさせる',()=>feedScreen(()=>shop(filter,returnTo)),'food-feed-link'));panel.append(card);
  }
 }render();
}
function feedScreen(returnTo=shop){
 enter('feed');const panel=el('section','feed-panel'),stock=el('div','feed-stock'),result=el('p','feed-result');result.setAttribute('role','status');const art=mascot(me(),true,'happy'),growth=el('p','feed-growth'),favorite=el('p','favorite-food',`すきな たべもの：${foodLabel(FAVORITE_FOOD[progress.avatar])}（+1 おまけ）`);root.append(heading('たべさせる',returnTo),add(panel,art,el('h2','',KID_AVATARS[progress.avatar].label),growth,favorite,result,stock),button('ショップへ',()=>shop('all',()=>feedScreen(returnTo)),'secondary-start'));
 function render(){growth.textContent=growthCopy();stock.replaceChildren();for(const item of SHOP_ITEMS.filter(x=>x.kind==='food')){const b=button('',()=>{const r=feedPet(progress,item.id);if(!r)return;persist();art.innerHTML=seedSVG(me(),'joy');art.dataset.mood='joy';art.classList.remove('feed-joy');void art.offsetWidth;art.classList.add('feed-joy');result.textContent=r.evolved?`やったね！ ${growthNames[r.stage]}に しんかしたよ！`:item.id===FAVORITE_FOOD[progress.avatar]?'だいすき！ おいしいな！':'おいしい！ すこし そだったよ。';tone(r.evolved?[523,659,784,1047]:[620,820],.13);render()},'food-choice');b.dataset.feed=item.id;b.disabled=!progress.food[item.id]||progress.growth[progress.avatar]>=GROWTH_MAX;add(b,foodArt(item.id),el('strong','',item.label),el('small','',`あと ${progress.food[item.id]}こ ／ +${foodPoints(progress.avatar,item)}`));if(item.id===FAVORITE_FOOD[progress.avatar])b.append(el('small','favorite-tag','だいすき！ +1'));stock.append(b)}if(progress.growth[progress.avatar]>=GROWTH_MAX&&!result.textContent)result.textContent='いちばん おおきく そだったよ！';else if(!result.textContent)result.textContent='たべものを えらんでね。'}render();
}
function dressUp(returnTo=home){
 const token=enter('dress');
 const draft={avatar:progress.avatar,background:progress.background,boardTheme:progress.boardTheme,stoneTheme:progress.stoneTheme,accessory:progress.accessory,clothes:progress.clothes};
 root.append(heading('きせかえ',returnTo),el('p','lesson-copy','すきな すがた・ばん・たま・ふくを えらぼう。 けってい すると おぼえるよ。'));
 const panel=el('section','dress-panel'),preview=el('section','dress-preview'),sample=makeBoard(()=>{}),avatar=mascot(me());
 const sampleRing=[1,2,3,4,5,6,4,2,1,3,1,2,3,5];sample.render(sampleRing);preview.append(add(el('div','dress-me'),avatar,el('strong','','じぶん')),sample.node,el('p','hint-note','あそぶ ときの みためだよ。'));
 const groups=[];
 function group(title,field,ids,labels,art){const wrap=el('div','dress-grid');wrap.setAttribute('role','group');wrap.setAttribute('aria-label',title);const bs=ids.map((v,i)=>{const b=button('',()=>{if(!active(token))return;draft[field]=v;applyLook(draft);avatar.innerHTML=seedSVG(me(draft));for(const f of ['accessory','clothes'])for(const b of panel.querySelectorAll(`[data-${f}].dress-choice`))b.querySelector('.mascot').innerHTML=seedSVG({...me(draft),[f]:b.dataset[f]});update()},'dress-choice');b.dataset[field]=v;add(b,art(v),el('strong','',labels[i]));wrap.append(b);return b});groups.push({field,ids,bs});panel.append(el('h2','',title),wrap)}
 const avatars=availableAvatars(progress);group('じぶん', 'avatar',avatars,avatars.map(v=>KID_AVATARS[v].label),v=>mascot(me({...draft,avatar:v,accessory:'none',clothes:'none'})));
 const paidBoards=ownedChoices(progress,'boardTheme');group('ばん','boardTheme',[...BOARD_THEMES,...paidBoards],['きの ばん','そら','はなぞの',...paidBoards.map(v=>SHOP_ITEMS.find(x=>x.boardTheme===v).label)],boardSample);
 const paidStones=ownedChoices(progress,'stoneTheme');group('たま','stoneTheme',[...STONE_THEMES,...paidStones],['あめだま','ほうせき','しんじゅ',...paidStones.map(v=>SHOP_ITEMS.find(x=>x.stoneTheme===v).label)],stoneSample);
 const acc=ownedChoices(progress,'accessory');group('アクセサリー','accessory',['none',...acc],['なし',...acc.map(v=>SHOP_ITEMS.find(x=>x.id===v).label)],v=>mascot({...me(draft),accessory:v}));
 const clothes=ownedChoices(progress,'clothes');group('ふく','clothes',['none',...clothes],['なし',...clothes.map(v=>SHOP_ITEMS.find(x=>x.id===v).label)],v=>mascot({...me(draft),clothes:v}));
 const backgrounds=ownedChoices(progress,'background');group('ホームの かざり','background',['none',...backgrounds],['はじめの そら',...backgrounds.map(v=>SHOP_ITEMS.find(x=>x.id===v).label)],backgroundArt);
 function update(){preview.dataset.homeBackground=draft.background;for(const {field,ids,bs} of groups)bs.forEach((b,i)=>b.setAttribute('aria-pressed',String(draft[field]===ids[i])))}
 update();root.append(add(el('div','dress-layout'),panel,preview));selectionAction(button('けってい',()=>{if(!active(token))return;Object.assign(progress,draft);persist();home()},'primary-action start'));
}
function recordTransferPanel(){
 const panel=add(el('section','parent-box record-transfer'),el('h2','','記録を引き継ぐ'));
 panel.append(el('p','','記録をファイルか文字で持ち出し、別の端末やブラウザーで読み込めます。処理は端末の中だけで行い、記録をどこにも送りません。'),el('p','','星・買った物・育ち・思い出・練習の進みなど、子ども向けの保存内容をまとめて写します。途中の対局と大人向けの記録は含みません。'));
 const status=el('p','transfer-status');status.setAttribute('role','status');
 const exported=el('textarea','record-text');exported.readOnly=true;exported.rows=5;exported.setAttribute('aria-label','うつす きろく');exported.spellcheck=false;exported.hidden=true;
 async function copy(){
  const text=exportProgress(progress);exported.hidden=true;exported.value='';let copied=false;
  try{await navigator.clipboard.writeText(text);copied=true}catch{
   // Try the legacy copy API on a temporary, off-screen field. The real
   // record field is only shown if both clipboard methods fail.
   const temporary=el('textarea');temporary.value=text;temporary.readOnly=true;temporary.style.cssText='position:fixed;left:-10000px;top:0';document.body.append(temporary);
   temporary.select();try{copied=document.execCommand('copy')}catch{}finally{temporary.remove()}
  }
  exported.before(status);status.textContent=copied?'きろくを コピーしたよ。 なくさない ところに はりつけてね。':'もじを えらんだよ。 コピーして、なくさない ところに はりつけてね。';
  if(!copied){exported.value=text;exported.hidden=false;exported.focus();exported.select()}
 }
 const download=button('ファイルに かきだす',()=>{const url=URL.createObjectURL(new Blob([exportProgress(progress)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='mancala-kids-record.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);exported.before(status);status.textContent='ファイルが みつからない ときは、もじを コピーしてね。'});
 panel.append(add(el('div','actions-row'),download,button('もじを コピーする',copy)),exported,el('h3','','記録を読み込む'),el('p','','読み込むと、今の記録を読み込んだ記録に置き換えます。二つの記録は合算しません。先に今の記録を書き出しておくと安心です。'));
 const file=el('input','record-file');file.type='file';file.accept='.json,application/json,text/plain';file.setAttribute('aria-label','きろくの ファイルを えらぶ');
 const pasted=el('textarea','record-text');pasted.rows=5;pasted.placeholder='コピーした きろくを ここに はりつける';pasted.setAttribute('aria-label','よみこむ きろく');pasted.spellcheck=false;
 const preview=el('div','import-preview');preview.hidden=true;preview.setAttribute('role','region');preview.setAttribute('aria-label','おきかえる まえの かくにん');let candidate=null;
 function inspect(text){preview.before(status);candidate=null;preview.replaceChildren();preview.hidden=true;try{candidate=parseProgress(text)}catch{status.textContent='この きろくは よみこめないよ。 マンカラの きろくか、もじが ぜんぶ あるかを たしかめてね。';return}
  const incoming=candidate;preview.hidden=false;preview.append(el('h3','','今の記録を置き換えます'),el('p','',`今：あつめた ★${starCount(progress)} ／ 読み込む記録：あつめた ★${starCount(incoming)}・つかえる ★${spendableStars(incoming)}`),el('p','','読み込む記録の方が少ない場合も、その内容に置き換えます。今の記録を残す時は「やめる」を押してください。'),add(el('div','actions-row'),button('やめる',()=>{candidate=null;preview.hidden=true;status.textContent='よみこみを やめたよ。 いまの きろくの ままだよ。'}),button('この きろくに おきかえる',()=>{if(candidate!==incoming)return;if(!saveProgress(storage,incoming)){status.textContent='この ブラウザーに ほぞんできなかったよ。 いまの きろくは かえていないよ。';return}Object.assign(progress,incoming);candidate=null;preview.hidden=true;updateStars();applyLook();status.textContent='きろくを よみこんだよ！';},'primary-action')));status.textContent='まだ おきかえていないよ。 したの ないようを たしかめてね。';
 }
 file.addEventListener('change',async()=>{const selected=file.files?.[0];if(!selected)return;try{inspect(await selected.text())}catch{preview.before(status);candidate=null;preview.hidden=true;status.textContent='ファイルを よめなかったよ。 もういちど えらんでね。'}});
 panel.append(add(el('label','record-file-label','きろくの ファイルを えらぶ'),file),pasted,button('はりつけた きろくを たしかめる',()=>inspect(pasted.value)),status,preview);return panel;
}
function parentPublicLinks(){
 const hf=DATA_BASE.match(/^(https:\/\/huggingface\.co\/datasets\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+)\/resolve\/[0-9a-fA-F]{40}\/(?:[^?#]*)$/)?.[1];
 const links=[
  ['紹介記事（note）',ARTICLE_URL,'解析を始めたきっかけ、初期盤面は先手必勝という解析結果、練習用サイトを作った経緯を紹介しています。勝敗表からコツを引き出す研究についても読めます。'],
  ['研究資料（GitHub）',GITHUB_URL,'解析器・検査器・練習用サイトのコードと、勝ち筋や最善手を選ぶ目安の研究、検証の記録を公開しています。勝敗表を作り直すこともできます。'],
  ['勝敗表（Hugging Face）',hf,'初期盤面から現れ得るすべての局面を含む勝敗表です。双方が最善を尽くしたときに、手番の人が勝つか負けるかが分かります。']
 ].filter(([,url])=>typeof url==='string'&&/^https?:\/\/[^\s]+$/.test(url.trim()));
 if(!links.length)return null;
 const list=el('ul','parent-list parent-public-link-list');
 for(const [label,url,description] of links){const a=el('a','',label);a.href=url.trim();a.target='_blank';a.rel='noopener noreferrer';list.append(add(el('li'),a,el('p','parent-public-link-description',description)))}
 return add(el('section','parent-box parent-public-links'),el('h2','','記事・公開資料へのリンク'),list);
}
function parent(){
 enter('parent');
 const section=(title,...items)=>add(el('section','parent-box'),el('h2','',title),...items);
 const para=t=>el('p','',t);
 const list=items=>add(el('ul','parent-list'),...items.map(t=>el('li','',t)));
 const pairs=items=>add(el('dl','parent-pairs'),...items.flatMap(([a,b])=>[el('dt','',a),el('dd','',b)]));
 const publicLinks=parentPublicLinks();
 const help=add(el('article','parent-help'),
  section('マンカラを楽しみながら強くなる',
   para('マンカラ・ベーシックの非公式の練習用サイトです。小学校の低学年から、遊びながら数え方や勝つためのこつを学べます。'),
   para('自分の穴から玉を1個ずつ配り、どちらかのゴールで配り終えると、終局していなければもう一度穴を選べます。自分の6つの穴を先に空にした人が勝ちです。'),
   para('このサイトで遊ぶのは自由で、無料です。サイトのプログラム・絵・文章を、作者の許諾なく複製・改変・配布することはできません。')),
  section('遊び方を選ぶ',pairs([
   ['すぐ あそぶ！','やさしいまめと、各穴1個・自分からの短い対局を始めます。'],
   ['じぶんで えらぶ','相手・玉の数・先手／後手／くじを選べます。二人対局もここから。'],
   ['れんしゅう','遊び方、4個ずつの序盤、クイズ、数える練習、みなおしノート、こつカードを選べます。'],
   ['ヒントなしで ちょうせん','ヒントも待ったもなし。終局後にふりかえりができます。'],
   ['シールちょう','集めたシールを見たり、獲得につながる遊びを選んだりできます。'],
   ['きせかえ','自分の姿・服・アクセサリー・盤・玉を選び、「けってい」で保存します。'],
   ['ショップ','遊んで集めた星で品物や食べ物を手に入れられます。'],['なかま・ずかん','12種類の姿を集め、思い出や育ち方を見られます。']]),
   para('左上の「ホーム」はいつでも最初の画面へ戻るボタンです。「もどる」は直前のメニューや練習の入口へ戻ります。途中の対局は同じタブで読み込み直しても続けられます。ホームなどに戻った時や対局を終えた時は続きの記録を消します。練習の途中の問題は再開しません。すでに獲得した星やシールは残ります。')),
  section('相手の強さ',pairs([
   ['まめ','初心者向け。相手が勝ちやすそうな手を選ぶことがあります。勝利を保証するものではありません。'],
   ['ぽこ','もう一度自分の番になる手が好き。少し先の手も考えます。'],
   ['こはく','ぽこより先を読んで手を選びます。'],
   [secretName(),'こはくに勝つと出会えます。大人向けの達人と同じく勝敗表を使い、勝つ手を逃しません。全手が負けなら、手番を渡した直後の相手の負け手の割合が最大の手を優先します。最善手が確認できず未確認の手がある時は最大8手先までの読みで代行するため、間違えることもあります。']]),
   para(`${secretName()}は勝敗表を使って手を選ぶので、次の組み合わせでは、どう選んでも勝てません。選んだ時は、勝った時の星の表示（かつと ★）を出さずに知らせます。`),
   list(['各穴1・2・4個：相手から（後手）','各穴3個：自分から（先手）']),
   para('反対の手番には勝つ道があります。くじを選ぶ時にも知らせます。'),
   para(`勝敗表を読めない時は${secretName()}も間違えることがあるので、知らせ方を切り替えます。その対局で勝った場合は、通常どおり星がもらえます。`)),
  section('ヒントの色',add(el('ul','parent-list parent-hints'),
   add(el('li'),el('span','hint-key green','みどり'),el('span','','勝てると確認できた手です。その後も正しく穴を選ぶ必要があります。★はおすすめ。次に自分が選ぶ時の勝てる手の割合を、相手の最も厳しい返し方、次に平均の順で比べます。必要な表を読めない時や読みの範囲を超える時は★を出しません。最短で勝つ手という意味ではありません。')),
   add(el('li'),el('span','hint-key purple','むらさき'),el('span','',`負けそうな時に粘る手。相手の勝てる手を少なくする目安で、勝ちを保証しません。${secretName()}との対局では紫を表示しません。`)),
   add(el('li'),el('span','hint-key blue','あお'),el('span','','勝敗の表が読めない時に、配り方などルールで確かめたこつを示します。勝てる手という意味ではありません。')))),
  section('星とショップ',list([
   '「あつめた ★」は、これまで獲得した星の合計です。買い物をしても減りません。',
   '「つかえる ★」は、獲得した星から実際に使った分を引いた数です。買い物はこちらの数を使います。',
   'お金はかかりません。星は対局や練習で獲得し、難しい相手や長い対局、ヒントなしの挑戦では勝った時の報酬が変わります。練習は初めて正解する問題ごとに星1個と成長1。解き直しでは増えません。',
   `高価な品や、${secretName()}に4個ずつで勝つなどの条件がある品もあります。食べ物や対局・初めての練習で姿を育てられます。成長は6段階です。最後まで育つと、好きな段階の姿を選べます。時間が経っても星や成長が減ること、育成の罰はありません。`])),
  section('保存と通信',list([
   '星・シール・勝数・挑戦の記録・みなおしノート・購入品・食べ物・成長・思い出・確定したきせかえ・選んだ成長段階・音と速さは、この端末のブラウザーに保存します。端末やブラウザーを変える時は、下の書き出し・読み込みで引き継げます。',
   '記録はこの端末の中だけに保存し、どこにも送りません。広告やアクセス解析はなく、外部の画像やフォントも読み込みません。',
   bundledTableDescription({EARLY_BASE,EARLY_MIN,FALLBACK_MAX,FALLBACK_SPARSE_MIN})+'それ以外やサイト内の表を取得できない時は配信先（Hugging Face）へ通信し、通常の接続情報が伝わります。通信ができない時は、分からない勝敗を断定しません。'])),
  section('大人向け・研究室',para('対局、ルール確認、勝ち筋練習、最善手クイズ、自由研究、研究結果を利用できます。'),add(el('p'),Object.assign(el('a','parent-research-link','おとなの けんきゅうしつへ'),{href:'adult.html'}))),
  ...(publicLinks?[publicLinks]:[]),
  recordTransferPanel(),
  section('記録を消す',para('この端末の星・シール・勝数・挑戦の記録・みなおしノート・購入品・購入額・食べ物・成長・思い出・実績で迎えたなかまを消します。購入したなかま・服・アクセサリー・盤・玉・背景も使えなくなります。'),para('無料の姿、無料の盤と玉の選択、音と速さの設定は残ります。購入や実績で迎えた姿を選んでいた場合は、最初の無料の姿に戻ります。書き出していない記録は元に戻せません。'),button('ほしと れんしゅうの きろくを けす',()=>{if(window.confirm('ほし・シール・きろく・かった もの・なかまの そだちを けす？')){const kept={avatar:FREE_AVATARS.includes(progress.avatar)?progress.avatar:FREE_AVATARS[0],boardTheme:BOARD_THEMES.includes(progress.boardTheme)?progress.boardTheme:'wood',stoneTheme:STONE_THEMES.includes(progress.stoneTheme)?progress.stoneTheme:'candy',sound:progress.sound,speed:progress.speed,speedVersion:2};Object.assign(progress,loadProgress({getItem:()=>JSON.stringify(kept)}));persist();home()}}))
 );
 root.append(heading('おうちの人へ'),help);
}

document.querySelector('#home-link').onclick=e=>{e.preventDefault();primeAudio();home()};document.querySelector('#parent').onclick=parent;
const savedRound=loadRound(roundStorage);
if(savedRound&&(savedRound.level!==3||savedRound.options.friend||metTeacher())){
 const {level,n,options}=savedRound,selectOpponent=()=>setup(options.friend,options.challenge);startGame(level,n,{...options,resume:savedRound,returnTo:options.quick?home:selectOpponent,selectOpponent});
}else home();
