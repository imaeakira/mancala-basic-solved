import {INITIAL,validate,flip,sum,terminal,sow,moves,locate,replay,moveKind} from './model.mjs';
import {Table,ABSENT} from './data.mjs';
import {chooseMove} from './ai.mjs';
import {DATA_BASE,FALLBACK_BASE,FALLBACK_MAX,GITHUB_URL,ARTICLE_URL} from './config.mjs';
const table=new Table(DATA_BASE,{fallbackBase:FALLBACK_BASE,fallbackMax:FALLBACK_MAX,onBusy:msg=>{if(msg)document.querySelector('#coverage').textContent=msg;else coverage()}}), page=globalThis.document?.querySelector('#page'), nav=globalThis.document?.querySelector('#nav');
const SAMPLE=[0,0,1,0,1,2,0,0,0,2,0,2];
const names=['先手','後手'], labels=['入門：ランダム','初級：連続着手','中級：4着手読み','上級：確定勝ち＋難しい応手','達人：完全表'];
const fmt=n=>n.toLocaleString('ja-JP'), valueText=v=>v===1?'勝ち':v===0?'負け':'未確認', valueClass=v=>v===1?'wintext':v===0?'losstext':'unknown';
function el(tag,cls='',text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function append(parent,...children){parent.append(...children.filter(x=>x!==null&&x!==undefined));return parent}
function btn(text,fn,cls='',disabled=false){const b=el('button',cls,text);b.type='button';b.disabled=disabled;b.onclick=fn;return b}
function select(label,items,value,fn){const l=el('label','',label),s=el('select');s.setAttribute('aria-label',label);for(const [v,t] of items){const o=el('option','',t);o.value=v;s.append(o)}s.value=String(value);s.onchange=()=>fn(s.value);return append(l,s)}
function panel(title,...children){return append(el('section','panel'),title?el('h2','',title):null,...children)}
function status(text,err=false){const e=el('div','status'+(err?' error':''),text);e.setAttribute('role','status');return e}
function heading(k,title,desc){page.append(el('div','eyebrow',k),el('h1','',title),el('p','intro',desc))}
function layout(left,right){page.append(append(el('div','columns'),append(el('div','stack'),...left),append(el('div','stack'),...right)))}
const DEFAULT_TAB='play';
let active=DEFAULT_TAB,epoch=0,mountedMotion=null,mountedVictory=null;
const alive=(token,tab)=>epoch===token&&active===tab;
function refresh(){const token=++epoch;const oldFocus=document.activeElement;const keepBoardFocus=oldFocus?.matches('.board button:focus-visible,.skip-motion:focus-visible');if(mountedMotion){mountedMotion.cancel();mountedMotion=null}mountedVictory?.cancel();page.replaceChildren();document.body.dataset.tab=active;for(const b of nav.querySelectorAll('button')){if(b.dataset.tab===active)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')}({learn:renderLearn,play:()=>renderGame(games.play,token),practice:()=>renderGame(games.practice,token),puzzles:()=>renderPuzzles(token),research:()=>renderResearch(token),results:()=>renderResults(token)})[active]();if(keepBoardFocus&&(active==='play'||active==='practice')){const target=page.querySelector('.skip-motion:not(:disabled),.board .pit:enabled');target?.focus({preventScroll:true})}}
function openTab(t){if(!['learn','play','practice','puzzles','research','results'].includes(t))t=DEFAULT_TAB;if(active!==t){if(active==='play'||active==='practice')games[active].celebrate=false;if(active==='puzzles'&&puzzle.session)puzzle.session.celebrate=false}if(active==='puzzles'&&t!=='puzzles'&&puzzle.session){puzzle.session.auto=false;puzzle.session.paused=true}active=t;refresh();window.scrollTo(0,0)}
if(nav)nav.onclick=e=>{const t=e.target.closest('button')?.dataset.tab;if(t){if(location.hash!==`#${t}`)location.hash=t;else openTab(t)}};
globalThis.window?.addEventListener('hashchange',()=>openTab(location.hash.slice(1)));
async function coverage(){const e=document.querySelector('#coverage');if(table.busy()){e.textContent=table.busy();return}try{const m=await table.manifest(),n=m.blocks.reduce((s,b)=>s+(b.count??b.positions),0);e.textContent=m.blocks.length===1225?(m.dense_max===48?'48石以下全局面':`${m.dense_max}石以下全局面＋${m.dense_max+1}石以上到達局面`):`開発用 / ${fmt(n)} 局面収録`;e.title=`${m.blocks.length} 区画。個別の読み込み失敗は未確認と表示します。`}catch(e2){e.textContent=table.busy()||`勝敗表を読めません（対局可能・${FALLBACK_MAX}石以下は同梱表）`;e.title=e2.message}}
// Presentation only. The model owns the route and final state; this expands its path into frames.
// Exported for Node tests; importing this module without a DOM does not start the UI.
export function adultSowFrames(p,goals,turn,m){
 const initial=[...p.slice(0,6),goals[turn],...p.slice(6),goals[1-turn]],lift=initial.slice();
 lift[m.hole]=0;const ring=lift.slice(),drops=m.path.map(slot=>{ring[slot]++;return {slot,ring:ring.slice()}});
 return {initial,lift,drops};
}
const visualSettings={speed:'normal',sound:true};
// Total presentation budgets in milliseconds, including lift and final emphasis.
const pace={slow:{lift:170,per:390,hold:250,cap:3400},normal:{lift:130,per:195,hold:180,cap:1800},fast:{lift:90,per:100,hold:100,cap:900}};
export function adultMotionTiming(n,speed){
 if(speed==='instant')return {lift:0,step:0,hold:0,total:0};
 const {lift,per,hold,cap}=pace[speed]||pace.normal,step=Math.min(per,(cap-lift-hold)/n);
 return {lift,step,hold,total:lift+n*step+hold};
}
// Preserve the current phase (and the fraction of a flight) when changing speed.
export function adultRetime(elapsed,n,old,next){
 if(elapsed<old.lift)return elapsed/old.lift*next.lift;
 const flightEnd=old.lift+n*old.step;
 if(elapsed<flightEnd)return next.lift+(elapsed-old.lift)/old.step*next.step;
 return next.lift+n*next.step+(elapsed-flightEnd)/old.hold*next.hold;
}
const motionQuery=globalThis.window?.matchMedia('(prefers-reduced-motion: reduce)');
function allowMotion(){return visualSettings.speed!=='instant'&&!motionQuery?.matches&&!document.hidden}
let audio=null;
function armAdultAudio(){if(!visualSettings.sound)return;try{const C=window.AudioContext||window.webkitAudioContext;if(!C)return;audio??=new C();if(audio.state==='suspended')audio.resume().catch(()=>{})}catch{/* Sound is optional, never blocks play. */}}
function adultTap(last=false){if(!visualSettings.sound||audio?.state!=='running')return;try{const t=audio.currentTime,base=last?820:590;for(const [f,a,d] of [[base,.055,.075],[base*2.37,.018,.035]]){const o=audio.createOscillator(),v=audio.createGain();o.type='sine';o.frequency.setValueAtTime(f,t);o.frequency.exponentialRampToValueAtTime(f*.76,t+d);v.gain.setValueAtTime(a,t);v.gain.exponentialRampToValueAtTime(.0001,t+d);o.connect(v);v.connect(audio.destination);o.start(t);o.stop(t+d+.01);o.onended=()=>{o.disconnect();v.disconnect()}}}catch{/* no audio device */}}
// A short, non-blocking victory effect. A replay/import/refresh is not a new win.
function victorySound(){
 const voices=[];const stop=()=>{for(const o of voices){try{o.stop()}catch{/* already stopped */}}};
 if(!visualSettings.sound||audio?.state!=='running')return stop;
 try{const t=audio.currentTime;for(const [i,f] of [523.25,659.25,783.99].entries()){
  const o=audio.createOscillator(),v=audio.createGain(),start=t+i*.085,end=start+.33;
  o.type='sine';o.frequency.setValueAtTime(f,start);v.gain.setValueAtTime(.0001,start);v.gain.exponentialRampToValueAtTime(.035,start+.025);v.gain.exponentialRampToValueAtTime(.0001,end);
  o.connect(v);v.connect(audio.destination);o.onended=()=>{o.disconnect();v.disconnect()};voices.push(o);o.start(start);o.stop(end+.01);
 }}catch{stop()}return stop;
}
function showVictory(stage,owner){
 if(!owner.celebrate)return;owner.celebrate=false;
 if(!stage.classList.contains('victory')||!allowMotion())return;
 const overlay=el('div','victory-light');overlay.setAttribute('aria-hidden','true');
 const halo=el('span','victory-halo'),sweep=el('span','victory-sweep');append(overlay,halo,sweep);stage.querySelector('.board-holder').append(overlay);
 const duration={slow:1500,normal:1200,fast:700}[visualSettings.speed]||1200;
 const opts={duration,fill:'both',easing:'ease-out'};
 const animations=[overlay.animate([{opacity:0},{opacity:1,offset:.22},{opacity:.9,offset:.65},{opacity:0}],opts),
  halo.animate([{transform:'scale(.88)'},{transform:'scale(1.045)'}],opts),sweep.animate([{transform:'translateX(-120%)'},{transform:'translateX(120%)'}],opts)];
 const mute=victorySound();const effect={mute,cancel(){for(const a of animations)a.cancel();overlay.remove();mute();if(mountedVictory===effect)mountedVictory=null}};
 mountedVictory=effect;animations[0].finished.then(()=>effect.cancel(),()=>{});
}
function setAdultSpeed(v){visualSettings.speed=v;if(v==='instant'){mountedVictory?.cancel();mountedMotion?.finish()}}
function toggleAdultSound(sound){visualSettings.sound=!visualSettings.sound;sound.textContent=visualSettings.sound?'音：オン':'音：オフ';sound.setAttribute('aria-pressed',String(visualSettings.sound));if(visualSettings.sound)armAdultAudio();else mountedVictory?.mute()}
const stoneColors=['jade','amber','mist','ink','moss','rose'];
const stoneColor=(slot,i)=>stoneColors[(slot*3+i*5+Math.floor(i/3))%stoneColors.length];
const physicalSlot=b=>Number(b.dataset.player)*7+(b.dataset.hole===undefined?6:Number(b.dataset.hole));
function stoneShape(i,count,slot){
 const stone=el('span','pebble '+stoneColor(slot,i));
 const pos=[[33,30],[68,34],[43,72],[75,71],[17,64],[50,49],[14,20],[84,20]];
 let x=50,y=50;if(count>1){if(i<8){[x,y]=pos[i]}else{const a=i*2.399963,r=16+20*((i%7)/6);x=50+Math.cos(a)*r;y=50+Math.sin(a)*r}}
 stone.style.setProperty('--x',`${x}%`);stone.style.setProperty('--y',`${y}%`);stone.style.setProperty('--rot',`${((i*37+slot*23)%100)-50}deg`);stone.style.setProperty('--size',count===1?'49%':count<=4?'38%':count<=8?'29%':'24%');return stone;
}
function paintSlot(b,count){
 b.dataset.count=String(count);b.querySelector('.count').textContent=String(count);
 const pile=b.querySelector('.stones');pile.replaceChildren(...Array.from({length:count},(_,i)=>stoneShape(i,count,physicalSlot(b))));
 b.setAttribute('aria-label',`${b.dataset.name}、石${count}個${b.dataset.evaluation?'、'+b.dataset.evaluation:''}`);
}
// Board is displayed with chosen player at bottom. Ring slots always refer to mover.
function boardView(p,{turn=0,bottom=turn,goals=[0,0],onHole=null,onSlot=null,marks=[],values=null,relative=true,playerLabels=null,allowedHoles=null}={}){
 const display=turn===bottom?p:flip(p),top=1-bottom,board=el('div','board'),playerNames=playerLabels||(relative?['手番の人','相手']:names);board.setAttribute('role','group');board.setAttribute('aria-label','マンカラ盤');
 const label=(player,row,side)=>{const x=el('div','rowlabel '+side);x.style.gridRow=row;append(x,el('span','seat-light'+(turn===player?' lit':'')),el('span','',`${playerNames[player]}の陣${turn===player?' ・手番':''}`),el('span','direction',side==='top'?'←':'→'));board.append(x)};label(top,1,'top');label(bottom,4,'bottom');
 function slotToMover(player,h){return player===turn?h:h+7}
 function pit(player,h,col,row,count){const slot=slotToMover(player,h),m=values?.find(v=>v.hole===h&&player===turn);const click=onSlot?()=>onSlot(slot):onHole&&player===turn&&count>0&&(!allowedHoles||allowedHoles.includes(h))?()=>onHole(h):null;
  const b=btn('',click||(()=>{}),'pit'+(marks.includes(slot)?' mark':'')+(m?.value===1?' win':m?.value===0?' loss':''),!click);b.style.setProperty('--col',col);b.style.gridRow=row;b.dataset.slot=slot;b.dataset.player=player;b.dataset.hole=h;b.dataset.name=`${playerNames[player]}の穴${h+1}`;b.dataset.evaluation=m?(m.absent?'未収録':valueText(m.value)):'';
  const stones=el('span','stones');stones.setAttribute('aria-hidden','true');append(b,el('span','num',String(h+1)),stones,el('span','count'));if(m?.value===1)b.append(el('span','hole-eval','勝'));else if(m?.value===0)b.append(el('span','hole-eval','負'));paintSlot(b,count);board.append(b)}
 for(let h=0;h<6;h++){pit(bottom,h,h+2,3,display[h]);pit(top,h,7-h,2,display[h+6])}
 for(const player of [top,bottom]){const slot=player===turn?6:13;const b=btn('',onSlot?()=>onSlot(slot):()=>{},'goal '+(player===bottom?'bottom-goal':'top-goal')+(marks.includes(slot)?' mark':''),!onSlot);b.dataset.slot=slot;b.dataset.player=player;b.dataset.name=`${playerNames[player]}のゴール`;const stones=el('span','stones');stones.setAttribute('aria-hidden','true');append(b,el('span','goal-label','ゴール'),stones,el('span','count'));paintSlot(b,goals[player]);board.append(b)}return board
}
// A single flying stone and a hand counter. Only changed holes are repainted on impact.
// No state writes here: cancellation/skip can only dispose of the visual projection.
function animateAdultMove(board,hand,detail,projection,done){
 const {move:m,frames}=projection,n=m.path.length,slots=new Map([...board.querySelectorAll('[data-slot]')].map(b=>[+b.dataset.slot,b]));
 const fly=el('span','flying-stone');fly.setAttribute('aria-hidden','true');board.append(fly);
 const source=slots.get(m.hole);let stopped=false,raf=0,step=0,start=null,lifted=false,prior=null,aim=null,speed=visualSettings.speed,timing=adultMotionTiming(n,speed);
 const handCount=n=>{hand.textContent=`手元 ${n} 石`;hand.dataset.remaining=n};
 const center=slot=>{const a=board.getBoundingClientRect(),b=slots.get(slot).getBoundingClientRect();return [b.left-a.left+b.width/2,b.top-a.top+b.height/2]};
 function clean(){if(stopped)return;stopped=true;cancelAnimationFrame(raf);fly.remove();board.classList.remove('sowing');source.style.removeProperty('--lift');for(const b of slots.values())b.classList.remove('lifting','landing','aim')}
 function finish(){if(stopped)return;clean();done()}
 board.classList.add('sowing');source.classList.add('lifting');handCount(0);detail.textContent=`穴${m.hole+1}から石を持ち上げる`;
 const tick=now=>{
  if(stopped)return;if(!allowMotion()){finish();return}if(start===null)start=now;
  if(speed!==visualSettings.speed){const next=adultMotionTiming(n,visualSettings.speed);start=now-adultRetime(now-start,n,timing,next);timing=next;speed=visualSettings.speed}
  const elapsed=now-start,{lift,step:ms,total}=timing;
  if(elapsed<lift){source.style.setProperty('--lift',`${-6*elapsed/lift}px`)}else{
   if(!lifted){lifted=true;source.classList.remove('lifting');source.style.removeProperty('--lift');paintSlot(source,frames.lift[m.hole]);handCount(n);fly.classList.add('visible')}
   // Absolute time, not a new clock per stone. After a slow frame catch up to
   // the scheduled ring, repainting each affected hole only once. Never alter the game.
   const progress=Math.max(0,(elapsed-lift)/ms),due=Math.min(n,Math.floor(progress+1e-9));
   if(due>step){
    const changed=new Set();for(let i=step;i<due;i++)changed.add(frames.drops[i].slot);
    const last=frames.drops[due-1];for(const slot of changed)paintSlot(slots.get(slot),last.ring[slot]);
    if(prior)prior.classList.remove('landing');prior=slots.get(last.slot);prior.classList.add('landing');step=due;handCount(n-step);adultTap(step===n);detail.textContent=`${step} / ${n} 石を配りました`;
    if(step===n){prior.classList.add('mark');fly.classList.remove('visible');detail.textContent=`最後の石：${prior.dataset.name}`}
   }
   const next=frames.drops[step],dest=next?slots.get(next.slot):null;
   if(aim!==dest){aim?.classList.remove('aim');aim=dest;if(dest){dest.classList.add('aim');fly.classList.remove(...stoneColors);fly.classList.add(stoneColor(physicalSlot(dest),next.ring[next.slot]-1))}}
   if(next){const a=center(step?frames.drops[step-1].slot:m.hole),b=center(next.slot),u=Math.min(1,Math.max(0,progress-step)),t=u*u*(3-2*u),arc=Math.sin(Math.PI*u)*Math.min(62,22+Math.hypot(b[0]-a[0],b[1]-a[1])*.20);
    fly.style.transform=`translate3d(${a[0]+(b[0]-a[0])*t}px,${a[1]+(b[1]-a[1])*t-arc}px,0) translate(-50%,-50%) scale(${1+.21*Math.sin(Math.PI*u)})`;
   }
  }
  if(elapsed>=total){finish();return}raf=requestAnimationFrame(tick);
 };
 raf=requestAnimationFrame(tick);return {cancel:clean,finish};
}
function actionList(acts,onMove,show=true){const div=el('div','actions');for(const m of acts){const t=show?(m.absent?'未収録':valueText(m.value??null)):'配り先', cls=show?valueClass(m.value??null):'';const b=btn('',()=>onMove?.(m.hole),'action'+(show&&m.value===1?' win':''),!onMove);append(b,el('strong','',`穴${m.hole+1}`),append(el('div'),el('div','',{end:'終局',again:'連続着手',pass:'相手へ手番'}[moveKind(m)]),el('div','small',`盤上 ${sum(m.board)}石・ゴールへ${m.goals?sum(m.goals):'—'}石`)),el('span','tag '+cls,t));if(show&&m.reason)b.title=m.reason;div.append(b)}return div}
function actionSummary(acts){const w=acts.filter(x=>x.value===1).length,a=acts.filter(x=>x.absent).length,u=acts.filter(x=>x.value===null&&!x.absent).length;return `${u||a?'確認できた':''}勝ち手 ${w} / ${acts.length} 手${u?`・未確認 ${u} 手`:''}${a?`・未収録 ${a} 手`:''}`}
function sideInfo(p){const {A,B,i}=locate(p);return `盤上 ${A+B}石 ／ 区画 (${A}, ${B}) ／ 番号 ${fmt(i)}`}
function winnerText(p,turn){const t=terminal(p);return t===null?'':`${names[t===1?turn:1-turn]}の勝ち！ 自陣の穴が空になりました。`}
// Lessons work without any fetch.
const lessons=[
 {title:'石を配る向き',text:'自分の空でない穴を選び、次の穴から番号の増える向きに1個ずつ配ります。穴①の4個を配ると最後はどこ？',p:[...INITIAL],h:0},
 {title:'自分のゴール',text:'穴③の4個を配ります。最後が自分のゴールなら、同じ人がもう一度指せます。',p:[...INITIAL],h:2},
 {title:'相手のゴール',text:'相手の穴にも相手のゴールにも配ります。穴⑥の8個で、最後に入る場所を当てましょう。',p:[0,0,0,1,0,8,1,1,1,1,1,1],h:5},
 {title:'一周しても飛ばさない',text:'穴③の15個を配ると、元の穴にも石を入れてもう一周に入ります。ゴール2つも通ります。',p:[0,0,15,0,0,0,1,0,0,0,0,0],h:2},
 {title:'ゴールは得点ではない',text:'自陣6穴が空になった瞬間に勝ち。穴⑥の1個を配り、最後の場所を選びましょう。',p:[0,0,0,0,0,1,2,1,0,0,0,1],h:5}
];
let lessonIndex=0,lessonAnswer=null,lessonShown=false;
function renderLearn(){heading('02 / LEARN','ルールを、手を動かして覚える。','ゴールの石を数えて競うゲームではありません。先に自分の6つの穴を空にすれば勝ちです。');const l=lessons[lessonIndex],m=sow(l.p,l.h),ok=lessonAnswer===m.last;
 const steps=el('div','lessonsteps');lessons.forEach((x,i)=>{const b=btn(`${i+1}. ${x.title}`,()=>{lessonIndex=i;lessonAnswer=null;lessonShown=false;refresh()});b.setAttribute('aria-current',i===lessonIndex?'true':'false');steps.append(b)});
 const b=boardView(lessonShown?m.physical:l.p,{turn:0,bottom:0,relative:false,goals:lessonShown?m.goals:[0,0],marks:lessonShown?[m.last]:[l.h],onSlot:lessonShown?null:s=>{lessonAnswer=s;lessonShown=s===m.last;refresh()}});
 const msg=lessonShown?`${ok?'正解！':'答え：'} ${m.last===6?'自分のゴール':m.last===13?'相手のゴール':m.last<6?`自分の穴${m.last+1}`:`相手の穴${m.last-6}`}。${{end:'自陣が空なので勝ちです。',again:'同じ人がもう一度着手します。',pass:'相手に手番が移ります。'}[moveKind(m)]}`:lessonAnswer===null?'最後の石が入る穴またはゴールを選んでください。':'そこではありません。選んだ穴から一つずつ数えてみましょう。';
 layout([panel(`LESSON ${lessonIndex+1} / 5`,steps,el('p','lessonrule',l.text),b,status(msg,lessonAnswer!==null&&!ok&&!lessonShown),lessonShown?el('p','note','配った順番：'+m.path.map(s=>s===6?'自分のゴール':s===13?'相手のゴール':s<6?`自分${s+1}`:`相手${s-6}`).join(' → ')):null,append(el('div','controls'),btn('答えを見る',()=>{lessonShown=true;refresh()},'',lessonShown),btn('もう一度',()=>{lessonAnswer=null;lessonShown=false;refresh()}),btn(lessonIndex===4?'対局に進む':'次のルール',()=>{if(lessonIndex===4)location.hash='play';else{lessonIndex++;lessonAnswer=null;lessonShown=false;refresh()}},'primary')))], [panel('5つの決まり',...['初めは各穴4個。先手から。','自分の穴を1つ選んで全部取り出す。','両方のゴールにも配る。元の穴も飛ばさない。','最後がどちらかのゴールなら連続着手。','自陣が空になった人がその場で勝つ。横取り・引き分けなし。'].map(x=>el('p','',x))),panel('次にできること',el('p','','入門の相手なら勝敗表がなくても遊べます。終盤の問題で勝ち手を探す練習もできます。'),btn('次の一手へ',()=>location.hash='puzzles'))]);}
function makeGame(practice=false){return {practice,board:[...INITIAL],start:[...INITIAL],turn:0,initialTurn:0,human:0,level:practice?4:0,nextHuman:0,nextLevel:practice?4:0,hint:practice?'ask':'ask',show:false,history:[],goals:[0,0],rev:0,pending:null,checking:false,note:'',aiNote:'',data:null,mark:[],motion:null,event:'start'}}
const games={play:makeGame(),practice:makeGame(true)};
function resetGame(g,p=INITIAL,turn=0){g.board=validate([...p]);g.start=g.board.slice();g.initialTurn=turn;g.turn=turn;g.history=[];g.goals=[0,0];g.rev++;g.pending=null;g.checking=false;g.show=false;g.note='';g.aiNote='';g.data=null;g.mark=[];g.motion=null;g.celebrate=false;g.event='start';refresh()}
// Selecting the next match never refreshes, cancels animation, changes the
// current opponent, or touches a revision. Only an explicit start applies it.
function startGame(g,p=INITIAL){
 if(!g.practice){g.human=g.nextHuman;g.level=g.nextLevel}
 resetGame(g,p);scrollMatch();
}
function commit(g,m){
 const before=g.board.slice(),goals=g.goals.slice(),turn=g.turn;
 g.motion=allowMotion()?{before,goals,turn,move:m,frames:adultSowFrames(before,goals,turn,m)}:null;
 g.history.push({board:before,turn,hole:m.hole,goals});g.goals[turn]+=m.goals[0];g.goals[1-turn]+=m.goals[1];g.board=m.board;g.event=moveKind(m);g.mark=[m.same?m.last:(m.last+7)%14];if(!m.same)g.turn=1-turn;
 g.celebrate=g.event==='end'&&(terminal(g.board)===1?g.turn:1-g.turn)===g.human;
 g.rev++;g.pending=null;g.checking=false;g.data=null;g.show=false;refresh();
}
async function humanMove(g,h){if(g.turn!==g.human||g.pending||g.checking||g.motion||terminal(g.board)!==null||!g.board[h])return;const m=sow(g.board,h);if(!g.practice){g.note='';commit(g,m);return}
 const rev=g.rev;g.checking=true;g.note='勝ちを保てるか確認中…';refresh();const acts=await table.actions(g.board);if(g.rev!==rev)return;g.checking=false;const chosen=acts.find(a=>a.hole===h);if(chosen.value===0&&acts.some(a=>a.value===1)){g.note=`穴${h+1}は勝ちを手放す手です。勝ち手：${acts.filter(a=>a.value===1).map(a=>`穴${a.hole+1}`).join('、')}。盤面を変えずにやり直せます。`;g.show=true;g.data={rev,acts};if(active==='practice')refresh();return}
 g.note=chosen.value===null?`勝ちの維持は未確認です。${chosen.reason}`:chosen.value===1?'勝ちを維持しました。':'この局面の選択は負けと確定しています。';if(active==='practice')commit(g,m);else{g.note='操作を中断しました。';g.rev++;g.data=null}}
function undo(g){if(!g.history.length)return;let idx=g.history.length-1;while(idx>=0&&g.history[idx].turn!==g.human)idx--;if(idx<0)idx=0;const s=g.history[idx];g.board=s.board;g.turn=s.turn;g.goals=s.goals;g.history=g.history.slice(0,idx);g.rev++;g.pending=null;g.checking=false;g.data=null;g.note='着手を戻しました。';g.aiNote='';g.show=false;g.motion=null;g.mark=[];g.celebrate=false;g.event='undo';refresh()}
function exportGame(g){const obj={version:1,rules:'mancala-basic-48',start:g.start,initialTurn:g.initialTurn,human:g.human,moves:g.history.map(x=>x.hole+1)};const url=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download='mancala-game.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
async function importGame(g,file){if(!file)return;const rev=g.rev;try{if(file.size>1000000)throw Error('棋譜が大きすぎます');const j=JSON.parse(await file.text());if(j.version!==1||j.rules!=='mancala-basic-48'||![0,1].includes(j.human)||!Array.isArray(j.moves)||j.moves.some(h=>!Number.isInteger(h)||h<1||h>6))throw Error('棋譜の形式が違います');const r=replay(j.start,j.initialTurn,j.moves.map(h=>h-1));if(g.rev!==rev)return;const goals=[0,0];g.history=r.history.map(s=>{const entry={board:s.board,turn:s.turn,hole:s.move.hole,goals:goals.slice()};goals[s.turn]+=s.move.goals[0];goals[1-s.turn]+=s.move.goals[1];return entry});g.start=j.start.slice();g.initialTurn=j.initialTurn;g.human=g.practice?0:j.human;g.board=r.board;g.turn=r.turn;g.goals=goals;g.rev++;g.pending=null;g.checking=false;g.data=null;g.show=false;g.note='棋譜を読み込みました。';g.aiNote='';g.motion=null;g.mark=[];g.celebrate=false;g.event='import';if(active===(g.practice?'practice':'play'))refresh()}catch(e){if(g.rev===rev){g.note=`読み込み失敗：${e.message}`;if(active===(g.practice?'practice':'play'))refresh()}}}
function scheduleAI(g){const tab=g.practice?'practice':'play';if(active!==tab||terminal(g.board)!==null||g.turn===g.human||g.pending||g.checking||g.motion)return;const rev=g.rev,pending={rev};g.pending=pending;setTimeout(async()=>{if(g.pending!==pending||g.rev!==rev)return;try{const result=await chooseMove(g.board,g.level,table);if(g.pending!==pending||g.rev!==rev)return;g.pending=null;if(active!==tab)return;g.aiNote=result.note;if(result.move)commit(g,result.move)}catch(e){if(g.pending===pending&&g.rev===rev){g.pending=null;g.note='相手の処理に失敗：'+e.message;if(active===tab){const m=moves(g.board)[0];if(m){g.aiNote='代行：最初の合法手';commit(g,m)}}}}},180)}
function scrollMatch(){if(window.matchMedia('(max-width: 900px)').matches)page.querySelector('.game-stage')?.scrollIntoView({block:'start',behavior:'instant'})}
function renderGame(g,token){
 const tab=g.practice?'practice':'play';if(g.practice)heading('03 / TRAINING','勝ちを手放さない。','先手で勝ち手を保つ練習。完全表を確認できないときは代行と未確認を明示します。');else page.append(append(el('div','match-heading'),el('h1','','対局'),el('p','intro','下段の穴を選んで対局。先に自陣を空にした人が勝ち。')));
 const motion=g.motion,over=terminal(g.board)!==null,human=g.turn===g.human&&!over&&!g.checking&&!g.pending&&!motion,show=g.hint==='always'||(g.hint==='ask'&&g.show),known=!motion&&show&&g.data?.rev===g.rev?g.data.acts:null;
 const controls=el('div','controls match-controls');if(!g.practice){
  append(controls,select(`次の自分の手番（今：${names[g.human]}）`,[[0,'先手'],[1,'後手']],g.nextHuman,v=>{g.nextHuman=+v}),
   select(`次の対局相手（今：${labels[g.level].split('：')[0]}）`,labels.map((x,i)=>[i,x]),g.nextLevel,v=>{g.nextLevel=+v}));
 }controls.append(btn('新しい対局',()=>startGame(g),'primary'),btn('小さい表で試す',()=>startGame(g,SAMPLE.slice())));
 const boardHolder=el('div','board-holder');let boardNode;
 const draw=acts=>{if(motion){boardNode=boardView(motion.before,{turn:motion.turn,bottom:g.human,relative:false,goals:motion.goals})}else boardNode=boardView(g.board,{turn:g.turn,bottom:g.human,relative:false,goals:g.goals,marks:g.mark,values:acts,onHole:human?h=>humanMove(g,h):null});
  const focus=document.activeElement?.closest('.board button');const slot=focus?.dataset.slot;boardHolder.replaceChildren(boardNode);if(slot!==undefined)boardNode.querySelector(`[data-slot="${slot}"]:enabled`)?.focus({preventScroll:true});};draw(known);
 const turnNow=motion?motion.turn:g.turn,thinking=!motion&&!over&&g.turn!==g.human,kind=motion?'sowing':over?'end':g.checking?'checking':thinking?'thinking':g.event;
 const msg=motion?`${names[turnNow]}の着手（${turnNow===g.human?'あなた':'相手'}）`:over?winnerText(g.board,g.turn):g.checking?'着手を確認中…':`${names[g.turn]}の手番（${g.turn===g.human?'あなた':'相手'}）`;
 const won=over&&(terminal(g.board)===1?g.turn:1-g.turn)===g.human;
 const signal=motion?'石を配っています':over?won?'あなたの勝ち':'相手の勝ち':g.checking?'勝敗を照合中':thinking?g.event==='pass'?'手番交代 · 相手が考えています':'相手が考えています':g.event==='again'?'連続着手 · もう一手':g.event==='pass'?'手番交代':g.event==='start'?'対局開始':g.event==='undo'?'着手を戻しました':g.event==='import'?'棋譜を再開':'着手を選択';
 const meta=append(el('div','meta match-meta'),el('strong','',msg),el('span','',`盤上 ${sum(motion?motion.before:g.board)}石 / ${g.history.length}手`));meta.setAttribute('role','status');
 const emblem=el('span',over&&!motion?'result-emblem':'event-dot');emblem.setAttribute('aria-hidden','true');
 const event=append(el('div','game-event '+kind),emblem,el('span','event-text',signal));event.setAttribute('role','status');
 const hand=el('span','hand-count',motion?'手元 0 石':'');const detail=el('span','motion-detail',motion?'石を配ります':g.mark.length?'金色の輪：最後の石':'下段があなたの陣');const skip=btn('演出を飛ばす',()=>mountedMotion?.finish(),'skip-motion',!motion);skip.hidden=!motion;
 const strip=append(el('div','motion-strip'),hand,detail,skip);
 const speed=select('演出の速さ',[['slow','ゆっくり'],['normal','標準'],['fast','速い'],['instant','演出なし']],visualSettings.speed,setAdultSpeed);
 const sound=btn(visualSettings.sound?'音：オン':'音：オフ',()=>toggleAdultSound(sound));sound.setAttribute('aria-pressed',String(visualSettings.sound));
 const stage=append(el('div','game-stage '+(over&&!motion?'finished '+(won?'victory':'defeat'):!motion&&g.event==='start'?'opening':'')),meta,event,boardHolder,strip,append(el('div','stage-key'),el('span','','● 金色の縁＝最後の石'),el('span','','緑の縁＝勝ち手（ヒント時）')));
 const history=el('div','history');g.history.forEach((s,i)=>history.append(el('span','',`${i+1}. ${names[s.turn]} 穴${s.hole+1}`)));if(!g.history.length)history.textContent='まだ着手はありません。';
 const file=el('input');file.type='file';file.accept='.json,application/json';file.hidden=true;file.onchange=()=>importGame(g,file.files[0]);
 const hints=el('div');const fill=acts=>{hints.replaceChildren(el('p','',actionSummary(acts)),actionList(acts,human?h=>humanMove(g,h):null));for(const reason of new Set(acts.map(x=>x.reason).filter(x=>x?.includes('表の置き場が混んでいます')||x?.includes('同梱表で確定'))))hints.append(el('p','note',reason));if(acts.some(x=>x.value===null))hints.append(el('p','note','未確認は勝ち負けのどちらでもありません。表を取得できない局面でも対局は続けられます。'));draw(acts)};
 if(motion)hints.append(el('p','small','配り終えてから勝敗を確認できます。'));else if(show){if(known)fill(known);else{hints.append(el('p','small','勝敗表を読み込み中…'));const rev=g.rev;table.actions(g.board).then(acts=>{if(g.rev===rev&&alive(token,tab)){g.data={rev,acts};fill(acts)}})}}else hints.append(el('p','small',over?'対局は終了しました。':'答えを表示すると、現在の手番から見た各着手の勝敗を確認できます。'));
 layout([panel(null,controls,stage,append(el('div','controls experience-controls'),speed,sound),motionQuery?.matches?el('p','small','端末の設定により配る動きを省略します。'):null,el('p','small','下段はあなたの陣。番号は各自から見た順番です。'),g.note?status(g.note,g.note.includes('未確認')||g.note.includes('手放す')):null,g.aiNote?el('p','note',`相手の直前の判断：${g.aiNote}`):null,append(el('div','controls record-controls'),btn('待った',()=>undo(g),'',!g.history.length),btn('棋譜を書き出す',()=>exportGame(g)),btn('棋譜を読み込む',()=>file.click()),file)),panel('着手の記録',history)], [panel('次の一手',append(el('div','controls'),select('ヒント表示',[['always','常に'],['ask','求めた時だけ'],['off','無し']],g.hint,v=>{g.hint=v;g.show=false;refresh()}),btn(show?'答えを隠す':'ヒントを表示',()=>{g.show=!show;g.hint='ask';refresh()},'',g.hint==='off'||over||!!motion),show&&!motion?btn('再取得',()=>{g.data=null;coverage();refresh()}):null),hints),append(el('details','panel match-explanation'),el('summary','',g.practice?'練習の約束':'強さの違い'),el('p','',g.practice?'負けと確定した手を選び、勝てる別の手がある場合は盤面を変えずに知らせます。未確認の手は断定せずに進めます。':'上級・達人は勝ち手が確認できれば必ずその手を選びます。表が不足していれば中級で代行します。上級の「難しい手」は人間の実測ではありません。'))]);
 page.querySelector('.columns')?.classList.add('game-columns');
 if(motion){const view=animateAdultMove(boardNode,hand,detail,motion,()=>{if(g.motion!==motion)return;g.motion=null;refresh()});mountedMotion={finish:view.finish,cancel:()=>{view.cancel();if(g.motion===motion)g.motion=null}}}else{showVictory(stage,g);scheduleAI(g)}
}
// Generated study content is local to the site; separate from live table queries.
const contentCache=new Map();
async function content(name){if(!contentCache.has(name))contentCache.set(name,fetch(`./content/${name}.json`).then(r=>{if(!r.ok)throw Error(`HTTP ${r.status}`);return r.json()}).then(x=>{if(x.version!==1||x.rules!=='mancala-basic-48')throw Error('研究データの形式が違います');return x}).catch(e=>{contentCache.delete(name);throw e}));return contentCache.get(name)}
// Study continuation: root answers come from the generated table-backed JSON;
// every later position uses Table.actions. Never use the heuristic opponent here.
export function adultPuzzleRoot(p){
 const board=validate(p.board),ms=moves(board),answers=p.actions;
 if(!Array.isArray(answers)||answers.length!==ms.length)throw Error('問題の答えが不正');
 const acts=ms.map(m=>{const a=answers.find(x=>x.hole===m.hole+1);if(!a||![0,1].includes(a.value)||a.same!==m.same||!Array.isArray(a.board)||a.board.length!==12||a.board.some((x,i)=>x!==m.board[i]))throw Error('問題の答えが不正');return {...m,value:a.value,reason:'勝敗表から生成した問題の答え'}});
 if(!acts.some(a=>a.value===1)||!acts.some(a=>a.value===0))throw Error('問題の答えが不正');
 return {board,turn:0,goals:[0,0],mark:[],acts,entry:null};
}
// Binary minimax: a confirmed win is optimal even with other unknowns;
// a losing move is optimal ONLY if every legal move is confirmed losing.
export function adultPuzzleBest(acts){
 if(!acts?.length)return null;
 const wins=acts.filter(a=>a.value===1);
 return wins.find(a=>moveKind(a)==='end')||wins[0]||(acts.every(a=>a.value===0)?acts[0]:null);
}
export function adultPuzzleValue(acts){return acts?.some(a=>a.value===1)?1:acts?.length&&acts.every(a=>a.value===0)?0:null}
export function adultPuzzleAdvance(s,h,source='manual'){
 if(terminal(s.board)!==null)throw Error('終局後の着手');
 const m=sow(s.board,h),goals=s.goals.slice(),a=s.acts?.find(x=>x.hole===h);
 goals[s.turn]+=m.goals[0];goals[1-s.turn]+=m.goals[1];
 return {board:m.board,turn:m.same?s.turn:1-s.turn,goals,mark:[m.same?m.last:(m.last+7)%14],acts:null,entry:{hole:h,turn:s.turn,value:a?.value??null,reason:a?.reason||'表は未確認',kind:moveKind(m),source}};
}
const puzzle={level:1,nextLevel:1,index:0,session:null,study:null};
const puzzleLevels=[[1,'入門・終盤'],[2,'初級・選択肢多め'],[3,'中級以上・勝ち手1つ']];
function nextPuzzle(ps){
 if(puzzle.nextLevel!==puzzle.level){puzzle.level=puzzle.nextLevel;puzzle.index=0}
 else puzzle.index=(puzzle.index+1)%Math.max(1,ps.length);
 puzzle.session=null;refresh();
}
// Research starts may be losing positions or have all winning moves. They are
// not quiz questions, and their root values come from the published analysis.
function newPuzzle(p){return {id:p.id,states:[p.study?{board:validate(p.board),turn:p.turn,goals:p.goals.slice(),mark:[],acts:researchActions(p.board,p.winning),entry:null}:adultPuzzleRoot(p)],cursor:0,hints:false,auto:false,paused:!!p.study,motion:null}}
function startResearchStudy(p,winning,{seat=1,goals=[0,0],human=seat,title='研究局面',quiz=false}={}){
 const turn=seat===human?0:1, labels=seat===0?['あなた','相手']:[`あなた（${names[human-1]}）`,`相手（${names[2-human]}）`];
 puzzle.study={id:'研究：'+title,study:true,quiz,board:p.slice(),winning,turn,goals:human===2?[goals[1],goals[0]]:goals.slice(),labels};puzzle.session=null;location.hash='puzzles';
}
function puzzleCurrent(s){return s.states[s.cursor]}
function puzzleJump(s,index){s.auto=false;s.paused=true;s.motion=null;s.celebrate=false;s.cursor=index;refresh()}
function puzzleMove(s,h,source,animate=true){
 if(active!=='puzzles'||puzzle.session!==s||s.motion)return;
 const before=puzzleCurrent(s);if(terminal(before.board)!==null||!before.board[h])return;
 const m=sow(before.board,h),after=adultPuzzleAdvance(before,h,source);
 s.states.splice(s.cursor+1);s.states.push(after);s.cursor++;
 s.celebrate=terminal(after.board)!==null&&(terminal(after.board)===1?after.turn:1-after.turn)===0;
 if(animate&&allowMotion())s.motion={before:before.board,goals:before.goals,turn:before.turn,move:m,frames:adultSowFrames(before.board,before.goals,before.turn,m)};
 refresh();
}
function renderPuzzles(token){
 heading('04 / PUZZLES',puzzle.study?'研究局面を、指して確かめる。':'勝つための、次の一手。','一手を選んだら、相手の応手を受けてその先まで体験できます。');
 const host=el('div','stack puzzle-host');page.append(host);host.append(panel(null,el('p','small','問題を読み込み中…')));
 (puzzle.study?Promise.resolve({puzzles:[]}):content('puzzles')).then(data=>{
  if(!alive(token,'puzzles'))return;
  const ps=data.puzzles.filter(x=>x.level===puzzle.level),p=puzzle.study||ps[puzzle.index%Math.max(1,ps.length)];
  const controls=p.study?append(el('div','controls'),btn('研究結果へ戻る',()=>{puzzle.study=null;puzzle.session=null;location.hash='results'}),btn('通常の問題へ',()=>{puzzle.study=null;puzzle.session=null;refresh()})):append(el('div','controls'),select(`次の問題の難度（今：${puzzleLevels.find(([v])=>v===puzzle.level)[1]}）`,puzzleLevels,puzzle.nextLevel,v=>{puzzle.nextLevel=+v}));
  host.replaceChildren();if(!p){host.append(panel(null,controls,status('この難度の問題はまだありません。別の難度を選び、次の問題を押してください。'),btn('次の問題',()=>nextPuzzle(ps),'primary')));return}
  const s=puzzle.session?.id===p.id?puzzle.session:(puzzle.session=newPuzzle(p));
  const pos=puzzleCurrent(s),motion=s.motion,over=terminal(pos.board)!==null,acts=pos.acts,best=adultPuzzleBest(acts),root=s.cursor===0;
  const current=()=>alive(token,'puzzles')&&puzzle.session===s&&puzzleCurrent(s)===pos;
  if(over&&!motion)s.auto=false;
  const winner=over?(terminal(pos.board)===1?pos.turn:1-pos.turn):null;
  const first=s.cursor?s.states[1].entry:null;
  const verdict=p.study&&!p.quiz?(first?`最初の穴${first.hole+1}：着手した側から見て${valueText(first.value)}（表の値）。`:'研究結果の局面です。自由に着手を試せます。'):first?`最初の穴${first.hole+1}：${first.value===1?'正解！ 勝ちを維持する手です。':first.value===0?'不正解：負けと確定した手です。相手の勝ち手を体験しましょう。':'勝敗は未確認です。'}`:'手番の人が勝てる穴を選んでください。';
  const canManual=!motion&&!over&&!!acts&&!s.auto&&(pos.turn===0||!best);
  const choose=h=>{if(!current()||!canManual)return;s.paused=false;puzzleMove(s,h,pos.turn===0?'manual':'manual-other')};
  const board=motion?boardView(motion.before,{turn:motion.turn,bottom:0,relative:false,goals:motion.goals,playerLabels:p.labels}):boardView(pos.board,{turn:pos.turn,bottom:0,relative:false,goals:pos.goals,playerLabels:p.labels,marks:pos.mark,values:s.hints?acts:null,onHole:canManual?choose:null});
  const eventText=motion?'石を配っています':over?winner===0?'あなたの勝ち':'相手の勝ち':!acts?'勝敗表を確認中…':pos.turn===1?(best?(s.paused?'相手の手番 · 一手ずつ確認':'相手の応手を確認しました'):'相手の手番 · 最善手は未確認'):'あなたの手番';
  const event=append(el('div','game-event '+(over&&!motion?'end':motion?'sowing':pos.turn===1?'thinking':'')),el('span',over&&!motion?'result-emblem':'event-dot'),el('span','event-text',eventText));event.setAttribute('role','status');
  const hand=el('span','hand-count',motion?'手元 0 石':'');const detail=el('span','motion-detail',motion?'石を配ります':pos.mark.length?'金色の輪：最後の石':'下段があなたの陣');
  const skip=btn('演出を飛ばす',()=>mountedMotion?.finish(),'skip-motion',!motion);skip.hidden=!motion;
  const stage=append(el('div','game-stage puzzle-stage '+(over&&!motion?'finished '+(winner===0?'victory':'defeat'):'')),append(el('div','meta match-meta'),el('strong','',p.study?p.id:`${p.id}　${puzzle.index%ps.length+1} / ${ps.length}`),el('span','',`盤上 ${sum(motion?motion.before:pos.board)}石 / ${s.cursor}手`)),event,append(el('div','board-holder'),board),append(el('div','motion-strip'),hand,detail,skip));
  const v=adultPuzzleValue(acts),evaluation=over?`実際の終局：${winner===0?'あなた':'相手'}の勝ち（ルールで確定）`:v===null?(acts?'現在の局面：勝敗は未確認。':'現在の局面：表を読み込み中…'):`現在の局面：${(pos.turn===0?v:1-v)===1?'あなたが勝てる':'相手が勝てる'}（最善手を続けた場合・表で確定）`;
  const prior=pos.entry;const last=prior?`${prior.turn===0?'あなた':'相手'}の穴${prior.hole+1} → ${{end:'終局',again:'連続着手',pass:'手番交代'}[prior.kind]}。着手した側から見て${valueText(prior.value)}${prior.value===null?'（表に届かない場合を含みます）':'（表の値）'}。`:'';
  const pausedAuto=()=>{s.auto=false;s.paused=true;refresh()};
  const step=()=>{if(!current())return;s.auto=false;s.paused=true;if(s.cursor+1<s.states.length){puzzleJump(s,s.cursor+1);return}if(best)puzzleMove(s,best.hole,'step',true)};
  const canStep=!motion&&(s.cursor+1<s.states.length||(!over&&!!best&&(!root||s.hints||(p.study&&!p.quiz))));
  const autoButton=s.auto?btn('自動を止める',pausedAuto,'primary'):btn('最後まで自動で進める',()=>{s.auto=true;s.paused=false;refresh()},'primary',!!motion||over||(root&&(!p.study||p.quiz))||!best);
  const navigation=append(el('div','controls puzzle-navigation'),btn('1手戻る',()=>puzzleJump(s,s.cursor-1),'',s.cursor===0),btn('1手進む',step,'',!canStep||s.auto),autoButton,
   !s.auto&&s.paused&&!motion&&!over&&pos.turn===1&&best?btn('相手の応手を再開',()=>{s.paused=false;refresh()}):null);
  const speed=select('演出の速さ',[['slow','ゆっくり'],['normal','標準'],['fast','速い'],['instant','演出なし']],visualSettings.speed,setAdultSpeed);
  const sound=btn(visualSettings.sound?'音：オン':'音：オフ',()=>toggleAdultSound(sound));sound.setAttribute('aria-pressed',String(visualSettings.sound));
  const reasons=acts?[...new Set(acts.filter(a=>a.value===null).map(a=>a.reason||'表は未確認'))]:[];
  const unknown=acts&&!best&&!over?el('p','note puzzle-unavailable','最善手を確定できないため、自動で先へ進めません。表を再取得するか、穴を自分で選んで進められます。未確認は負けではありません。'):null;
  const hintPanel=panel('各手の勝敗',s.hints?(acts?actionList(acts,canManual?choose:null):el('p','small',over?'終局です。':'表を読み込み中…')):el('p','small','ヒントを表示すると、現在の手番から見た各着手の勝敗が分かります。'),...reasons.map(r=>el('p','note',r)),el('p','note','勝敗表は勝ち・負けの2値です。勝ち手があればその手、全手が負けならそのうち1手を選びます。同じ値の手の最短・最長は保証しません。'));
  hintPanel.classList.add('puzzle-hints');
  const history=el('div','history puzzle-history');if(!s.cursor)history.textContent='まだ着手はありません。';else s.states.slice(1,s.cursor+1).forEach((x,i)=>history.append(el('span','',`${i+1}. ${x.entry.turn===0?'あなた':'相手'} 穴${x.entry.hole+1}（${valueText(x.entry.value)}）`)));
  const primary=panel(null,controls,stage,status(verdict,first?.value===0),el('p','puzzle-evaluation',motion?'配り終えてから現在の局面を確認します。':evaluation),!motion&&last?el('p','note',last):null,unknown,navigation,
   append(el('div','controls'),btn(s.hints?'ヒントを隠す':root?'答えを見る':'ヒントを表示',()=>{s.hints=!s.hints;refresh()},'',!!motion||over),acts?.some(a=>a.value===null)?btn('表を再取得',()=>{pos.acts=null;pos.request=null;coverage();refresh()},'',!!motion):null,btn('もう一度',()=>{puzzle.session=null;refresh()}),p.study?null:btn('次の問題',()=>nextPuzzle(ps),'primary')),
   append(el('div','controls experience-controls'),speed,sound));
  host.append(primary,hintPanel,panel('着手の記録',history),panel('研究へ',btn('この局面を編集する',()=>{research.board=pos.board.slice();research.mode='edit';research.history=[];location.hash='research'})));
  if(motion){const view=animateAdultMove(board,hand,detail,motion,()=>{if(s.motion!==motion)return;s.motion=null;refresh()});mountedMotion={finish:view.finish,cancel:()=>{view.cancel();if(s.motion===motion)s.motion=null}};return}
  if(over){s.auto=false;showVictory(stage,s);return}
  if(!acts){
   pos.request??=table.actions(pos.board).then(a=>{pos.acts=a;pos.request=null;return a},e=>{pos.acts=moves(pos.board).map(m=>({...m,value:null,reason:`表を読めません：${e.message}`}));pos.request=null;return pos.acts});
   pos.request.then(()=>{if(current())refresh()});return;
  }
  if(!best){if(s.auto){s.auto=false;s.paused=true;refresh()}return}
  if(s.auto||(!s.paused&&pos.turn===1))setTimeout(()=>{if(current()&&!s.motion&&(s.auto||(!s.paused&&pos.turn===1)))puzzleMove(s,best.hole,s.auto?'auto':'reply',!s.auto)},s.auto?120:180);
 }).catch(e=>{if(alive(token,'puzzles'))host.replaceChildren(panel(null,status(`問題を読めません：${e.message}`,true),btn('再取得',()=>{coverage();refresh()})))})
}
const research={mode:'edit',board:[...INITIAL],history:[],treeName:'opening',nextTreeName:'opening',path:[],note:''};
function renderResearch(token){heading('05 / EXPLORE','盤面を変え、勝敗を調べる。','盤も編集も、上段は相手（左から穴6〜1）、下段は手番の人（左から穴1〜6）です。');const modes=append(el('div','tabs'),btn('自由盤面',()=>{research.mode='edit';refresh()},research.mode==='edit'?'primary':''),btn('序盤の木',()=>{research.mode='tree';refresh()},research.mode==='tree'?'primary':''));page.append(modes);if(research.mode==='tree'){renderTree(token);return}
 const p=research.board,inputs=[];
 // The visual order mirrors boardView: top 6→1, bottom 1→6.
 // Store inputs by model index, not DOM order, so validate() always receives a then b.
 const inputRow=(side,indices)=>{const row=el('div','edit '+side);indices.forEach(i=>{const h=i%6+1,input=el('input');input.type='number';input.min='0';input.max='48';input.step='1';input.value=p[i];input.dataset.boardIndex=i;input.setAttribute('aria-label',`${i<6?'手番':'相手'}の穴${h}`);inputs[i]=input;row.append(append(el('label','',`穴${h}`),input))});return row};
 const edit=append(el('div','board-editor'),el('h3','','相手（b） ←'),inputRow('edit-top',[11,10,9,8,7,6]),el('h3','','手番の人（a） →'),inputRow('edit-bottom',[0,1,2,3,4,5]));const move=h=>{const m=sow(p,h);research.history.push(p);research.board=m.board;research.note={end:'着手した人の自陣が空になったので、着手した人の勝ちで終局です。',again:'同じ手番が続きます。',pass:'手番が移ったので、上下を入れ替えました。'}[moveKind(m)];refresh()};const holder=el('div');holder.append(boardView(p,{onHole:terminal(p)===null?move:null}));const answers=append(el('div'),el('p','small','表を読み込み中…'));
 const update=()=>{try{const q=validate(inputs.map(x=>x.value.trim()===''?NaN:Number(x.value)));research.board=q;research.history=[];research.note='編集した局面です。';refresh()}catch(e){error.textContent=e.message}};const error=el('p','losstext');error.setAttribute('role','status');layout([panel(null,el('div','meta',sideInfo(p)),holder,terminal(p)!==null?status(terminal(p)===1?'手番の人の勝ち（自陣が空）':'相手の勝ち（相手の陣が空）'):null,research.note?el('p','note',research.note):null,append(el('div','controls'),btn('1手戻す',()=>{research.board=research.history.pop();research.note='';refresh()},'',!research.history.length),btn('初期局面',()=>{research.board=[...INITIAL];research.history=[];research.note='';refresh()}),btn('小さい表の局面',()=>{research.board=SAMPLE.slice();research.history=[];research.note='';refresh()}))),panel('盤面の編集',edit,error,append(el('div','controls'),btn('この盤面を調べる',update,'primary'),btn('手番を交換',()=>{research.board=flip(p);research.history=[];research.note='手番の人と相手を入れ替えました。';refresh()})))],[panel('勝敗と全着手',answers,btn('再取得',()=>{coverage();refresh()})),panel('番号について',el('p','','盤と編集は同じ並びです。内部では手番の穴1〜6、相手の穴1〜6の順に表を引きます。石数は48個以下、空の陣も含めて全局面を定義しています。'))]);
 Promise.all([table.lookup(p,{coverage:true}),table.actions(p)]).then(([v,acts])=>{if(!alive(token,'research'))return;answers.replaceChildren(append(el('p'),el('strong',valueClass(terminal(p)??v.value),`手番の人：${terminal(p)!==null?valueText(terminal(p))+'（ルールで確定）':v.absent?'未収録':valueText(v.value)}`)),el('p','note',v.reason),el('p','',actionSummary(acts)),actionList(acts,move));holder.replaceChildren(boardView(p,{onHole:terminal(p)===null?move:null,values:acts}));for(const reason of new Set(acts.map(a=>a.reason).filter(r=>r===ABSENT||r?.includes('表の置き場が混んでいます')||r?.includes('同梱表で確定'))))if(reason!==v.reason)answers.append(el('p','note',reason));if(acts.some(a=>a.value===null&&!a.absent))answers.append(el('p','note','通信または未取得の手は未確認です。'))})}
function renderTree(token){const host=el('div','stack');page.append(host);host.append(panel(null,el('p','small','木を読み込み中…')));content(research.treeName).then(tree=>{if(!alive(token,'research'))return;const path=research.path;let id=tree.root;for(const h of path){id=tree.nodes[id]?.moves.find(m=>m.hole===h)?.child;if(id===null||id===undefined)break}const node=tree.nodes[id];if(!node)throw Error('木の節がありません');const p=validate(node.board),ms=moves(p);const acts=node.moves.map(m=>({...ms.find(x=>x.hole===m.hole-1),value:m.value,child:m.child,reason:'生成済みの木'}));const choose=h=>{const m=acts.find(x=>x.hole===h);if(m?.child!==null&&m?.child!==undefined){research.path.push(h+1);refresh()}else{research.board=sow(p,h).board;research.mode='edit';research.history=[];research.note='木の先を自由盤面で調べます。';refresh()}};host.replaceChildren(append(el('div','columns'),append(el('div','stack'),panel(null,append(el('div','controls'),select(`次に開く木の種類（今：${research.treeName==='opening'?'初期局面':'小さい表の見本'}）`,[['opening','初期局面'],['sample-tree','小さい表の見本']],research.nextTreeName,v=>{research.nextTreeName=v}),btn('選んだ木を開く',()=>{if(research.treeName!==research.nextTreeName){research.treeName=research.nextTreeName;research.path=[];refresh()}})),el('p','small',`深さ ${path.length} / ${tree.depth}　経路：${path.join(' → ')||'根'}`),boardView(p,{onHole:terminal(p)===null?choose:null,values:acts}),status(`手番の人：${valueText(node.value)}`),append(el('div','controls'),btn('前の節へ',()=>{path.pop();refresh()},'',!path.length),btn('根へ戻る',()=>{research.path=[];refresh()},'',!path.length),btn('自由盤面で調べる',()=>{research.board=p;research.history=[];research.mode='edit';refresh()})))),append(el('div','stack'),panel('枝を選ぶ',node.expanded?actionList(acts,choose):el('p','','ここは生成した木の末端です。自由盤面で先を調べられます。'),el('p','note','生成時の表による値です。未確認は負けを意味しません。深さ・節数の上限で枝がない場合は自由盤面に移ります。')))))}).catch(e=>{if(alive(token,'research'))host.replaceChildren(panel(null,status(`木を読めません：${e.message}`,true),btn('再取得',()=>{coverage();refresh()})))})}
// All values below originate in the locally generated analysis JSON. A path is
// reconstructed using the same rule model as play; no second move engine.
export function researchPosition(initial,path){
 const board=Array(12).fill(initial),goals=[0,0];let p=board,turn=0;
 for(const h of path){if(terminal(p)!==null)throw Error('終局後の着手');const m=sow(p,Number(h)-1);goals[turn]+=m.goals[0];goals[1-turn]+=m.goals[1];p=m.board;if(!m.same)turn=1-turn}
 return {board:p,turn,goals};
}
function researchActions(p,winning){return moves(p).map(m=>({...m,value:winning.includes(m.hole+1)?1:0,reason:'全48石の分析結果（生成時の表）'}))}
const sourceLabels={reach_uniform:'到達局面の均等抽出',walk_random:'模擬対局・無作為',walk_mixed:'模擬対局・混合方策',endgame_all:'8石以下の全非終局'};
const sourceNotes={reach_uniform:'初期盤から到達可能な非終局（先後ラベルなし）。層ごとに集合を一様復元抽出、標本上限以下は全数。',walk_random:'両者が毎着手、合法手を一様に選ぶ模擬対局。各石数に達した対局ごとにその層から1局面を均等抽出。',walk_mixed:'両者が毎着手80%で安全複合、20%で無作為手を選ぶ模擬対局。各石数に達した対局ごとにその層から1局面を均等抽出。人間の実測ではありません。',endgame_all:'到達可能性を問わない、8石以下の全非終局。標本誤差はありません。'};
const ruleLabels={rightmost:'右端',leftmost:'左端',extra_right:'連続優先',fewest_own:'自陣残石最少',most_goals:'両ゴール最多',avoid_reply_extra:'相手の連続穴を減らす',finish_extra_own:'上がり・連続・自陣最少',finish_safe_extra_own:'安全複合'};
const ruleNotes=['一番右の空でない穴','一番左の空でない穴','連続着手を優先、その中で右端','着手後の自陣の残石が最少','今回の着手で両ゴールに入る石の合計が最多','相手の手番で連続できる穴数が最少（自分が続ける・即勝ちは0）','今の手番で上がり切れる ＞ 連続着手 ＞ 自陣残石最少','今の手番で上がり切れる ＞ 相手の次の手番での上がりを避ける ＞ 連続着手 ＞ 自陣残石最少 ＞ 相手の連続穴数最少'];
const pct=v=>v==null?'—':`${(v*100).toFixed(1)}%`, num=v=>v==null?'—':fmt(v), ci=(lo,hi)=>lo==null||hi==null?'—':`${pct(lo)}–${pct(hi)}`;
const pathText=p=>p?[...p].map(x=>'①②③④⑤⑥'[+x-1]).join(' → '):'初期局面';
function resultTable(headers,rows,cls=''){
 const tab=el('table','result-table '+cls),tr=el('tr');headers.forEach(h=>{const t=el('th','',h);t.scope='col';tr.append(t)});tab.append(append(el('thead'),tr));
 const body=el('tbody');for(const row of rows){const r=el('tr');for(const [i,x] of row.entries()){const cell=el(i===0?'th':'td');if(i===0)cell.scope='row';if(x instanceof Node)cell.append(x);else cell.textContent=String(x);r.append(cell)}body.append(r)}tab.append(body);
 const holder=append(el('div','result-table-scroll'),tab);holder.tabIndex=0;holder.setAttribute('role','region');holder.setAttribute('aria-label',headers.join('、'));return holder;
}
function rateBar(v,kind=''){const bar=el('div','result-bar '+kind),fill=el('span');fill.style.width=v==null?'0%':`${v*100}%`;bar.setAttribute('aria-hidden','true');bar.append(fill);return bar}
const resultsState={path:'',mode:'strategy',nextMode:'strategy',source:'reach_uniform',n:48,rule:'finish_safe_extra_own',pattern:null,patternB:null,example:0,revealed:new Set(),pop:48};
function resultSection(id,k,title,...children){const s=panel(null,el('div','eyebrow',k),el('h2','',title),...children);s.id='result-'+id;s.classList.add('result-section');return s}
function openingResults(d){
 const state=resultsState,first=el('div','result-first-grid'),treeHost=el('div','result-opening-view');
 const root=d.tree[''],completed=d.first.filter(r=>r[1]),winning=completed.filter(r=>r[2]);
 const firstSection=resultSection('first','01 / FIRST TURN','初期局面は'+(root[1]?'先手の勝ち':'後手の勝ち'),el('p','result-lead',`各穴${d.initial}石から、両者が最善手を続けた場合。最初の穴は ${root[2].split('').join('・')}。初回手番${completed.length}通りのうち、先手が勝てるのは ${winning.map(r=>pathText(r[0])).join(' と ')} です。`),first,el('p','note','③だけではまだ同じ手番です。上の着手列は初回手番が終わるまでの全経路。選ぶと次の「序盤の勝ち筋」の盤に反映されます。出所：first_turn.tsv / opening_root.tsv と解析器の初期局面報告。'));
 const treeSection=resultSection('opening','02 / OPENING','序盤の勝ち筋を辿る',el('p','','勝つ側が右端の勝ち手を選ぶ例と、相手の全応手を穴選択5着手まで展開。全合法手の木では③→⑤など、別の勝ち筋や相手の誤りも辿れます。'),treeHost);
 function draw(){
  if(state.mode==='strategy'&&!(state.path in d.strategy))state.path='';
  if(!(state.path in d.tree))state.path='';
  const path=state.path,node=d.tree[path],{board,turn,goals}=researchPosition(d.initial,path),acts=researchActions(board,[...node[2]].map(Number)),choice=d.strategy[path],allowed=acts.filter(a=>state.mode==='all'||!choice||a.hole+1===choice);
  const children=allowed.filter(a=>path+String(a.hole+1) in d.tree&&(state.mode==='all'||path+String(a.hole+1) in d.strategy));
  const choose=h=>{if(children.some(a=>a.hole===h)){state.path+=String(h+1);draw()}};
  first.replaceChildren(...completed.map(([p,,v])=>{const b=btn('',()=>{state.path=p;state.mode=p in d.strategy?'strategy':'all';state.nextMode=state.mode;draw();treeSection.scrollIntoView({block:'start'})},'result-first-choice '+(v?'is-win':'is-loss'));b.setAttribute('aria-pressed',String(path===p));append(b,el('strong','',pathText(p)),el('span',v?'wintext':'losstext',v?'先手 勝ち':'先手 負け'));return b}));
  const actionButtons=el('div','result-branch-grid');for(const a of acts){const next=children.includes(a),b=btn('',()=>choose(a.hole),'result-branch '+(a.value?'is-win':'is-loss'),!next);append(b,el('strong','',`穴${a.hole+1}　${valueText(a.value)}`),el('span','small',next?(choice===a.hole+1&&state.mode==='strategy'?'この勝ち筋の手':moveKind(a)==='again'?'連続着手':'次の節へ'):'表の評価・ここでは枝なし'));actionButtons.append(b)}
  const seat=turn+1, firstWin=turn===0?node[1]:1-node[1];
  treeHost.replaceChildren(append(el('div','controls'),select(`次の木の範囲（今：${state.mode==='strategy'?'勝ち筋の例・全応手':'全合法着手の木'}）`,[['strategy','勝ち筋の例・全応手'],['all','全合法着手の木']],state.nextMode,v=>{state.nextMode=v}),btn('範囲を切り替える',()=>{state.mode=state.nextMode;draw()}),btn('初期局面',()=>{state.path='';draw()},'',!path),btn('1手戻る',()=>{state.path=path.slice(0,-1);draw()},'',!path)),
   el('p','result-path',`${pathText(path)}　${path.length} / ${d.depth}着手　${sum(board)}石`),status(`手番：${names[turn]} ／ 手番側は${valueText(node[1])} ／ 最善手なら${firstWin?'先手':'後手'}が勝つ`),
   append(el('div','result-board-stage'),boardView(board,{turn,bottom:0,goals,relative:false,values:acts,onHole:choose,allowedHoles:children.map(a=>a.hole)})),
   el('p','note',terminal(board)!==null?'終局です。':path.length===d.depth?'収録した木の末端です。勝ち手一覧はこの局面でも分析済みです。続きは勝敗表で調べます。':choice&&state.mode==='strategy'?'この勝ち筋では勝つ側の手を1つ選択。他の勝ち手は全合法着手の木で確認できます。':'枝を選んで次の局面へ進めます。'),actionButtons,
   append(el('div','controls'),terminal(board)===null?btn('手番側で続きを体験',()=>startResearchStudy(board,[...node[2]].map(Number),{seat,goals,title:pathText(path)}),'primary'):null,terminal(board)===null&&seat===2?btn('先手側で続きを体験',()=>startResearchStudy(board,[...node[2]].map(Number),{seat,goals,human:1,title:pathText(path)})):null,btn('自由盤面で調べる',()=>{research.board=board.slice();research.mode='edit';research.history=[];research.note='研究結果の局面（手番相対）';location.hash='research'})),
   el('p','note',`出所：opening_strategy.tsv（${fmt(Object.keys(d.strategy).length)}節点）／ opening_tree.tsv（${fmt(Object.keys(d.tree).length)}節点）。勝ち筋は一例で最短勝ちは未評価。木の先は公開表が必要な場合があり、読めない値は未確認になります。`));
 }
 draw();return [firstSection,treeSection];
}
function accuracyResults(d){
 const state=resultsState,host=el('div','result-accuracy-view');
 function draw(){
  const rows=d.accuracy[state.source],r=rows.find(x=>x[0]===state.n)||rows.at(-1);state.n=r[0];const [n,mode,sample,winning,...scores]=r,base=scores.at(-1),index=d.heuristic_rules.indexOf(state.rule);
  const options=Object.entries(sourceLabels).filter(([k])=>d.accuracy[k]?.length);
  const controls=append(el('div','controls'),select('出所',options,state.source,v=>{state.source=v;draw()}),select('盤上の石数',rows.map(x=>[x[0],`${x[0]}石`]),n,v=>{state.n=+v;draw()}));
  const chart=el('div','result-rate-chart');for(const [i,id] of [...d.heuristic_rules,'random'].entries()){const a=scores[i],v=id==='random'?a[0]:a[1],lo=id==='random'?a[1]:a[2],hi=id==='random'?a[2]:a[3];chart.append(append(el('div','result-rate-row'),append(el('div','result-rate-label'),el('strong','',id==='random'?'無作為手（期待値）':ruleLabels[id]),el('strong','',pct(v))),rateBar(v,id==='random'?'baseline':''),el('div','small',`${id==='random'?'期待正答':`${num(a[0])} / ${num(winning)} 件`}　95%区間 ${ci(lo,hi)}`)))}
  const trend=resultTable(['石数','勝局面数','選んだ目安','無作為','95%区間（目安）'],rows.map(x=>{const a=x[4+index],b=x.at(-1);return [`${x[0]}石`,num(x[3]),pct(a[1]),pct(b[0]),ci(a[2],a[3])]}),'result-trend');
  host.replaceChildren(controls,el('p','note',sourceNotes[state.source]),el('p','result-sample',`標本 ${fmt(sample)}局面 ／ 勝ち手がある局面 ${fmt(winning)}件 ／ ${mode==='iid_uniform_with_replacement'?'復元抽出':mode==='census'?'全数':mode==='iid_games_conditional_on_layer'?'対局ごと・層ごと1局面':mode}`),chart,
   el('h3','','石数ごとの比較'),select('比較する目安',d.heuristic_rules.map(id=>[id,ruleLabels[id]]),state.rule,v=>{state.rule=v;draw()}),trend);
 }
 draw();const glossary=append(el('details','result-details'),el('summary','','8つの目安の定義'),...d.heuristic_rules.map((id,i)=>append(el('p'),el('strong','',ruleLabels[id]+'：'),el('span','',ruleNotes[i]))),el('p','note','最後の同点は右端（左端の規則を除く）。最後の2つは短い先読みを要します。'));
 return resultSection('heuristics','03 / HEURISTICS','人の目安はどこまで当たるか',el('p','','勝ち手がある非終局だけを分母とする、1着手の正答率です。対局の勝率ではありません。4つの出所は別々に比較します。無作為は勝ち手数÷合法手数の平均。区間は個別の95%区間（目安はWilson、無作為はHoeffding、全数は両端一致）。分母0件は —（未定義）で表示します。'),host,glossary,el('p','note','同じ標本で比較した値です。人間の実測分布ではなく、確定的な最良の人間用攻略法を示すものではありません。出所：heuristics.tsv / random_baseline.tsv / sample_stats.tsv。'));
}
function endgameResults(d){
 const host=el('div','result-pattern-view'),state=resultsState,patterns=[...new Set(d.patterns.map(r=>r[1]))];
 function draw(){const pattern=patterns.includes(state.pattern)?state.pattern:patterns[0],rows=d.patterns.filter(x=>x[1]===pattern),r=rows.find(x=>x[2]===state.patternB)||rows[0];state.pattern=pattern;state.patternB=r[2];const [,arr,B,n,count,wins,rate,common,classification]=r;
  host.replaceChildren(append(el('div','controls'),select('自陣の穴1〜6',patterns.map(x=>[x,x.replaceAll(',',' · ')]),pattern,v=>{state.pattern=v;draw()}),select('相手の総石数',rows.map(x=>[x[2],`${x[2]}石`]),B,v=>{state.patternB=+v;draw()})),
   el('p','small','下段の盤と同じく、左から穴1〜6です。'),append(el('div','result-pattern-pits'),...arr.split(',').map((x,i)=>append(el('div'),el('small','',`穴${i+1}`),el('strong','',x)))),status(`${classification==='always_win'?'常に勝ち':classification==='always_loss'?'常に負け':'相手の配置で異なる'} ／ ${num(wins)} / ${num(count)}局面が勝ち（${pct(rate)}）`),el('p','','相手の全配置で共通する勝ち手：'+(common==='-'?'なし':common.split(',').map(h=>'穴'+h).join('・'))),el('p','note',`盤上${n}石。相手の穴配置は指定していません。この集計は個別局面の答えとは異なります。`));}
 draw();return resultSection('endgame','04 / ENDGAME','終盤の確実な規則',append(el('div','result-certificates'),append(el('article'),el('strong','','規則1　今の手番で上がり切る'),el('p','','今の手番で自陣を空にできる着手は必ず勝ち手。連続着手を含みます。')),append(el('article'),el('strong','','規則2　相手の即手番上がりを許す'),el('p','','自分が勝たずに手番を渡し、相手がその手番で自陣を空にできる着手は必ず負け手。全合法手がこれなら負け局面。'))),el('p','','2規則は十分条件であり、残りの局面を判定できるとは限りません。以下は8石以下の全非終局での適用範囲です。'),resultTable(['石数','全数','勝局面','規則1','規則2（全手）','判定不能'],d.endgame.filter(r=>r[1]).map(r=>[r[0],num(r[1]),num(r[2]),num(r[4]),num(r[5]),num(r[6])])),el('h3','','自陣3石以下の配置を引く'),host,el('p','note','出所：endgame_rules.tsv / endgame_patterns.tsv。全数の集計であり、相手の配置が違えば結果が変わる場合があります。'));
}
function mistakesResults(d){
 const state=resultsState,host=el('div','result-mistake-view');
 function draw(){const [source,n,p,bad,winning,trap]=d.examples[state.example];const [k,den,errors,rate,lo,hi]=trap,reveal=state.revealed.has(state.example);
  host.replaceChildren(append(el('div','controls'),select('例題',d.examples.map((x,i)=>[i,`例${i+1}・${x[1]}石・${sourceLabels[x[0]]}`]),state.example,v=>{state.example=+v;draw()})),el('p','','安全複合が選ぶ穴：'+bad+'。本当に勝ち手でしょうか？'),append(el('div','result-board-stage'),boardView(p,{values:reveal?researchActions(p,winning):null})),append(el('div','controls'),btn(reveal?'答えを隠す':'答えを見る',()=>{if(reveal)state.revealed.delete(state.example);else state.revealed.add(state.example);draw()}),btn('次の一手として試す',()=>startResearchStudy(p,winning,{seat:0,title:`誤答例${state.example+1}`,quiz:true}),'primary')),reveal?status(`穴${bad}は負け。勝ち手は ${winning.map(x=>'穴'+x).join('・')}。`):null,
   el('p','note',`同じ出所・${n}石・勝ち手${k}通りの勝局面における安全複合の誤答：${num(errors)} / ${num(den)}件（${pct(rate)}、95%区間 ${ci(lo,hi)}）。`));}
 draw();return resultSection('mistakes','05 / TRAPS','間違えやすい局面を試す',el('p','','安全複合が負け手を選ぶ選抜例です。出所・石数帯ごとに最大2例、同じ盤は重複掲載しません。代表頻度や因果関係は示しません。'),host,el('p','note','出所：mistakes.tsv / trap_stats.tsv（勝ち手の通り数別の同じ層）。'));
}
function populationResults(d){
 const state=resultsState,host=el('div','result-population-view');function draw(){const rows=d.population.filter(x=>x[0]===state.pop),layer=d.layers.find(x=>x[0]===state.pop);host.replaceChildren(append(el('div','controls'),select('偏りを見る石数',d.layers.map(x=>[x[0],`${x[0]}石`]),state.pop,v=>{state.pop=+v;draw()})),el('p','result-sample',`非終局：${num(layer[2])} / ${num(layer[1])}局面が勝ち（${pct(layer[3])}）`),resultTable(['自陣 A','相手 B','差 A−B','局面数','勝ちの割合'],rows.map(x=>[x[1],x[2],x[3],num(x[4]),append(el('div','result-inline-rate'),el('span','',`${pct(x[6])}${x[7]?'（終局）':''}`),rateBar(x[6]))])))}
 draw();return resultSection('population','06 / POPULATION','全局面の統計',el('p','metric',fmt(d.positions)),el('p','','48石以下の全局面数（終局を含む）。各層の主集計は非終局のみ。偏りは手番側の自陣と相手陣の石数差です。手番側の勝ち割合は先手勝率ではありません。全局面が等確率に現れる意味でもありません。'),el('h3','','石数ごとの非終局'),resultTable(['石数','非終局数','勝局面数','勝ちの割合'],d.layers.map(x=>[x[0],num(x[1]),num(x[2]),append(el('div','result-inline-rate'),el('span','',pct(x[3])),rateBar(x[3]))])),el('h3','','石数・両陣の偏りごとの全局面'),host,el('p','note','終局を含む行は明記。目録の勝ち数からの厳密集計であり、全局面を逐次検査した結果ではありません。出所：population.tsv / population_layers.tsv。'));
}
function verificationResults(d){
 const complete=d.verification.status==='complete'&&d.verification.manifest_sha256===d.manifest&&d.verification.positions===d.positions&&!!d.verification.evidence;return resultSection('verification','07 / VERIFICATION','確かめた事',append(el('div','result-checklist'),...[[true,'独立の2つの解析器','22石以下の全276区画でSHA-256まで一致（docs/dataset-card.md）。'],[true,'以前の研究の表','27石以下の全局面で不一致0件（docs/dataset-card.md）。'],[true,'全区画の読み戻し',`${fmt(d.blocks)}区画・${fmt(d.positions)}局面の読み戻し完了（full48_verify.txt）。`],[complete,'独立の検査器による全局面の局所整合',complete?d.verification.evidence:'確認中。全区画の読み戻し・目録集計とは別の検査です。']].map(([ok,title,note])=>append(el('article'),el('strong','',title),el('span',ok?'wintext':'unknown',ok?'済み':'確認中'),el('p','note',note)))),el('p','note','計算と独立照合は異なる確認です。表による結論は表の正しさを前提とします。'),el('p','result-digest',`元表目録 SHA-256：${d.manifest}`),el('h3','','模擬対局の先後比較'),resultTable(['方策','対局数','先手勝ち','先手勝率','95%区間'],d.seats.map(x=>[sourceLabels[x[0]],num(x[1]),num(x[2]),pct(x[4]),ci(x[5],x[6])])),el('p','note','模擬方策の対局勝率であり、人間の実測勝率や最善手の勝率ではありません。出所：seat_stats.tsv。'));
}
function renderResults(token){
 heading('06 / RESULTS','全48石の研究結果。','勝敗表が示す結論と、盤を使って確かめる攻略の手がかり。');const host=el('div','stack results-host');page.append(host);host.append(panel(null,el('p','small','研究結果を読み込み中…')));
 content('research').then(d=>{if(!alive(token,'results'))return;const sections=[...openingResults(d),accuracyResults(d),endgameResults(d),mistakesResults(d),populationResults(d),verificationResults(d)];const links=el('div','result-index');sections.forEach(s=>links.append(btn(s.querySelector('h2').textContent,()=>s.scrollIntoView({block:'start'}))));const method=append(el('details','result-details'),el('summary','','解析方法・関連資料'),el('p','','局面は手番側から見た12個の石数。着手で盤上の石が減るか、減らない場合は穴番号×石数の合計が増えるため、局面は循環せず、終局から勝敗を逆向きに求められます。区画の番号順に1局面1ビットで記録し、サイトは必要な塊を取得します。連続着手では子の値を維持、手番交代では反転します。'),el('p','note','元表からの転記照合と、元表の独立検査は異なります。'));for(const [url,label] of [[GITHUB_URL,'GitHub（コード・データの検証）'],[ARTICLE_URL,'研究記事']]){if(url){const a=el('a','',label);a.href=url;a.rel='noopener noreferrer';method.append(append(el('p'),a))}}host.replaceChildren(links,...sections,method)}).catch(e=>{if(alive(token,'results'))host.replaceChildren(panel(null,status(`研究結果を読めません：${e.message}`,true),btn('再取得',()=>refresh())))})
}
if(page&&nav){
 document.addEventListener('pointerdown',()=>{if(active==='play'||active==='practice'||active==='puzzles')armAdultAudio()},{capture:true,passive:true});
 document.addEventListener('keydown',()=>{if(active==='play'||active==='practice'||active==='puzzles')armAdultAudio()},{capture:true});
 document.addEventListener('visibilitychange',()=>{if(document.hidden){mountedVictory?.cancel();mountedMotion?.finish()}});
 motionQuery?.addEventListener('change',()=>{if(motionQuery.matches){mountedVictory?.cancel();mountedMotion?.finish()}});
 openTab(location.hash.slice(1));coverage();
}
