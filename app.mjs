import {INITIAL,validate,flip,sum,terminal,sow,moves,locate,replay,moveKind} from './model.mjs';
import {Table,ABSENT} from './data.mjs';
import {chooseMove,advancedSearch,ADVANCED_DEPTH,ADVANCED_NODES,advancedFallback,rankWinningHints,rankMatchHints} from './ai.mjs';
import {DATA_BASE,FALLBACK_BASE,FALLBACK_MAX,GITHUB_URL,ARTICLE_URL} from './config.mjs';
const table=new Table(DATA_BASE,{fallbackBase:FALLBACK_BASE,fallbackMax:FALLBACK_MAX,onBusy:msg=>{if(msg)setTableNotice(msg);else coverage()}}), page=globalThis.document?.querySelector('#page'), nav=globalThis.document?.querySelector('#nav');
// BEGIN GENERATED PRACTICE POSITIONS
export const ADULT_PRACTICE_POSITIONS=Object.freeze([{"board":[3,2,1,1,3,0,3,0,0,0,1,1],"path":"55234144251133251253454516443241152263246432112352433645664","wins":[2,3,4,5]},{"board":[1,1,7,1,0,1,1,2,0,0,2,4],"path":"65213152243526356611415566435156235211532546354","wins":[6]},{"board":[1,1,2,0,1,4,1,0,0,1,1,0],"path":"3144553223165221614426134421334611546455324453211325425162463614541532352445643","wins":[1,2,3]},{"board":[4,1,2,2,0,4,1,2,0,0,2,1],"path":"5445611156131446156234231124613315325226453123654","wins":[2,3,4,6]},{"board":[1,2,0,0,4,2,0,0,2,7,1,0],"path":"5212312324354162654621465523262566453251163246","wins":[1,2,6]},{"board":[1,0,0,6,1,2,0,0,0,0,1,3],"path":"661325435265134512334264621326446514635653356113225334","wins":[1]},{"board":[3,1,0,2,0,0,0,5,1,0,3,0],"path":"661241622521311331264235622331432644315622316346155426351435612436","wins":[4]},{"board":[0,2,3,2,0,2,0,3,0,1,1,5],"path":"15663326431634415526334656324556112543564356564352415153","wins":[4,6]},{"board":[2,1,2,0,4,2,0,0,1,4,2,1],"path":"3446626324116431226153641356543261451243642","wins":[1,2,5,6]},{"board":[0,0,0,1,1,0,2,1,7,0,1,7],"path":"1345622641154633653146255221124525124652346","wins":[4]},{"board":[2,0,3,0,0,2,1,0,2,0,5,1],"path":"41132142233426356526513451361253456545215663441224654","wins":[3,6]},{"board":[3,0,2,0,0,4,0,2,0,0,1,0],"path":"34342353611564416353546426345154224153523455642233415223634545312643524","wins":[1,3]},{"board":[3,2,3,0,3,1,0,2,3,0,1,1],"path":"3161554462565335413624551224423621553345126125644","wins":[1,2,5,6]},{"board":[2,1,0,0,1,1,2,0,3,2,1,3],"path":"5344233521133653461245412512436543631516464231516542","wins":[1,2]},{"board":[0,1,4,2,0,1,0,3,0,0,3,1],"path":"225241253256341624623445662143135116324465126624341244332155466211354","wins":[2,4,6]},{"board":[1,5,0,2,0,0,2,0,0,1,2,1],"path":"31621335241544266435113561426225316244112665354115656123264536","wins":[2,4]},{"board":[1,0,4,1,2,0,0,0,1,2,1,1],"path":"3651614244112332665311544154235435644226431156533541125643116122","wins":[1,5]},{"board":[0,1,1,0,2,4,0,0,0,2,0,2],"path":"26225466325112234352136224335124512531621425561133643241152521136221354","wins":[3]},{"board":[1,0,3,3,3,1,0,3,0,1,4,1],"path":"11324613522644643363461654356465234265142114312623","wins":[1,5,6]},{"board":[4,1,0,1,0,0,2,2,0,2,2,1],"path":"4411252435512415456431236443115146523532653646546122335463","wins":[2,4]},{"board":[1,3,1,2,3,1,0,3,0,2,0,0],"path":"36124324251221651253325436433144526215543546115524514563614225451123611536","wins":[1,3,5,6]},{"board":[0,1,1,0,0,0,2,0,8,0,1,0],"path":"341511412564364351223466321142243266526143526426115634465221452662","wins":[3]},{"board":[2,4,1,0,9,0,0,0,0,0,1,1],"path":"665123366315563631153466331556441153612152643261421523153644","wins":[2,3,5]},{"board":[1,0,1,0,2,0,0,0,5,0,1,2],"path":"42523631612213156465532161365641561223563545165114226615326415246","wins":[1,3]},{"board":[3,0,0,0,3,0,0,1,0,2,0,4],"path":"23615344521431661643533466255253664136214332562335446223544635143","wins":[1]},{"board":[0,1,6,2,4,0,0,0,0,1,0,0],"path":"3141323321614332461522112421655112243263122434551153435611625464361234544615262213","wins":[2,5]},{"board":[1,1,2,4,2,0,0,2,0,0,0,1],"path":"6326252241232365123125433564324251153264115213256136133265642154363611425","wins":[1,2,4,5]},{"board":[0,0,4,3,0,6,2,0,1,0,1,0],"path":"54236225423216443113366326251452312443645631123344556132452","wins":[3]},{"board":[3,0,0,1,0,4,0,0,3,0,5,1],"path":"11625664536341245321646566226526142336532244615432","wins":[4,6]},{"board":[1,1,3,0,0,3,1,1,0,2,4,0],"path":"61142312623431616451432412442356456633142653424554113562546441612346253","wins":[6]},{"board":[0,1,4,1,2,0,1,1,0,1,5,1],"path":"14512645553623642244343651524633544654224513564124216463","wins":[5]},{"board":[1,2,1,1,0,4,0,1,0,2,0,1],"path":"4264151342163643542435634416564152563341243535216152646324613542236415315","wins":[1,2,4]},{"board":[2,1,2,1,0,0,0,2,1,3,0,1],"path":"4652651312342542114635135225534363145661624451633422563516","wins":[1]},{"board":[1,1,1,3,6,1,0,0,1,0,0,1],"path":"24644522142613342546112246462132635411336465624456324361634112265","wins":[1,6]},{"board":[3,0,4,4,1,0,3,0,1,0,1,0],"path":"235625142344623643152266113145535262314153665215546626","wins":[4,5]},{"board":[1,1,3,1,5,0,0,0,2,1,0,1],"path":"235311426562411262526133542365363251411426354324116612215","wins":[1,2]},{"board":[0,1,3,4,0,0,0,3,2,0,0,1],"path":"21124425211613223213255512415224554351663561165542324556236114651","wins":[2]},{"board":[1,3,2,1,0,3,0,2,0,1,0,1],"path":"2622165236251631643524464351615443122513352644236122451636431551","wins":[1,2,3,4]},{"board":[2,0,2,3,7,1,0,0,2,1,2,0],"path":"65126613436152253622331224551231635452156342243344116125443622","wins":[6]},{"board":[0,6,0,1,1,1,2,0,1,4,0,0],"path":"13652632526441132423165533141516322141615463516516332","wins":[6]},{"board":[1,0,1,2,1,1,1,0,3,1,0,1],"path":"635541552445155123654436541326613553251423224451352216336441641126523562","wins":[1,5]},{"board":[1,2,1,2,0,2,1,0,2,0,1,0],"path":"53241153352431551653345511624121544565144362312651221345311352422354561321654","wins":[1,3,4,6]},{"board":[0,2,0,2,0,1,0,1,2,2,3,4],"path":"146151152453612534634635162642461231655161445263143251","wins":[2,4]},{"board":[0,0,2,0,0,1,0,0,0,6,0,3],"path":"155131536426521641146562313446213522654122144652253334662135426526112345253","wins":[3]},{"board":[2,1,0,2,2,1,0,2,2,4,3,1],"path":"64346332164315114422355136425412535645325432436631","wins":[1,2,5,6]},{"board":[0,0,0,0,5,1,0,1,1,3,4,5],"path":"5523241364216566235616221346563135521524364423341","wins":[6]},{"board":[0,7,1,2,0,2,0,1,0,3,0,0],"path":"625361341321441621312265431663123123324255215416624331536115","wins":[4,6]},{"board":[1,0,1,4,1,2,0,6,0,0,1,4],"path":"66316254355336512456345313224664511316531254","wins":[1,4,5,6]},{"board":[0,1,1,2,1,1,4,0,2,0,0,0],"path":"4422316245112262454161223561413643621235326466243546226334556612","wins":[2,5,6]},{"board":[1,1,2,0,4,1,0,4,0,0,0,0],"path":"3143665226346556135514443124326644216152636241165561436312415646","wins":[1,5]},{"board":[0,0,1,1,1,4,1,1,0,2,1,0],"path":"556615443554244126523145626326145621364115342331615624331442556132","wins":[3]},{"board":[4,0,2,0,3,1,0,1,0,1,1,1],"path":"14163546332465122651423624365431433424316611562335422455132664321","wins":[5,6]},{"board":[1,1,3,1,3,0,2,0,0,1,0,2],"path":"553232466136242133561414614652114236136614452244365","wins":[1,2,5]},{"board":[0,0,0,4,1,1,0,2,1,0,1,5],"path":"4122466163112653462514413115514551235624613225536445563153421354","wins":[4,6]},{"board":[3,0,1,5,1,0,0,1,0,2,2,2],"path":"62314254165125531432544531522436521634665562631236","wins":[4,5]},{"board":[3,0,0,4,0,0,1,0,1,1,3,2],"path":"1623261514123265264331436114262352413415226413263532261334562","wins":[4]},{"board":[4,1,2,4,2,0,1,0,0,0,1,1],"path":"23661442664234615342614361552243415516213352646","wins":[2,3,4,5]},{"board":[0,0,0,4,1,0,4,2,0,1,1,1],"path":"53441632611632245632632143123161456446253316242334655566142533","wins":[4]},{"board":[2,2,2,2,0,0,1,1,0,2,2,1],"path":"551445364326332264155346345426112342651256213445113252663","wins":[1,3,4]},{"board":[1,0,2,0,3,4,1,1,0,0,1,0],"path":"32134531453126135412614234651213446551231224615233144661533215132446","wins":[1]},{"board":[0,1,2,2,3,0,1,0,1,2,1,3],"path":"344665544511442411465365245142465513341542312442365324355653144236126","wins":[5]},{"board":[2,0,0,7,1,2,0,0,0,0,1,4],"path":"66153314321543663546265261461353215633642316543122532534","wins":[1,6]},{"board":[1,3,3,4,1,1,1,0,1,2,0,0],"path":"2614654126161533216334433546345334112654351643325516","wins":[1,4,5,6]},{"board":[2,1,1,0,2,1,0,3,2,3,0,1],"path":"6354262543344621564512545652335165321435632564165","wins":[3]},{"board":[1,4,0,2,1,0,2,0,3,3,4,0],"path":"1623621654333461635136261232615363413544362561632","wins":[2,4,5]},{"board":[0,4,0,3,0,0,3,0,0,1,0,8],"path":"155435266131255431162216124344553344653312534536","wins":[4]},{"board":[0,0,1,2,1,5,1,0,0,0,1,3],"path":"43211426656264533326616525645236513514316116552253421154262215331524","wins":[3]},{"board":[3,0,1,2,2,1,1,0,2,2,1,0],"path":"3442324354522334612332153151164552325134265213264316314526316453226","wins":[6]},{"board":[0,1,2,5,0,1,0,0,3,0,1,4],"path":"66335314422143651263634546316253124623451152214","wins":[2,3,6]},{"board":[6,1,0,0,0,1,2,1,5,0,3,1],"path":"524216445521124254652546262364426155313246654","wins":[1,6]},{"board":[0,0,3,1,1,6,0,0,3,1,3,2],"path":"325411334456653362552446324526336551363154411522","wins":[5,6]},{"board":[1,3,1,3,0,1,1,1,0,2,1,0],"path":"644536425541564116552233544364556241513641641122355316","wins":[1,4,6]},{"board":[0,1,1,1,1,0,0,8,0,1,0,2],"path":"124426223412356416134213656622133531254431662114453365612463543615","wins":[4]},{"board":[3,0,1,1,3,8,0,1,0,0,2,1],"path":"43511662515643422166345345214253215264336421","wins":[1,3,5]},{"board":[1,1,1,3,1,2,0,4,0,0,0,0],"path":"154352446256613324614335611246325543145311356125424356416153355644255136","wins":[1,2,4,5,6]},{"board":[3,2,0,3,2,5,0,0,5,0,0,0],"path":"5134416513356541261133246443613446155512623456","wins":[1,4,5,6]},{"board":[0,0,0,1,1,1,1,2,2,0,3,5],"path":"31643223144541363311563234516544362441526454451156345225443546134","wins":[4,6]},{"board":[1,3,1,1,1,0,4,0,2,1,4,2],"path":"32623613256412621421425621125512246563211624654362","wins":[1,2,4,5]},{"board":[1,4,0,2,2,1,0,2,2,0,0,2],"path":"551265244643516321142552513246653326561362134556611435","wins":[5,6]},{"board":[0,2,2,1,2,1,0,2,1,1,1,1],"path":"553265163142565242351234213552314261264211343365524233645564611","wins":[2,6]},{"board":[2,0,1,0,13,0,0,0,0,0,2,2],"path":"343624522135163423446154234166311642344652344","wins":[5]},{"board":[0,1,0,0,2,1,0,1,1,3,2,7],"path":"3416543511216336525616233542523543454221556223561314","wins":[2,6]},{"board":[1,2,0,0,1,8,0,1,1,1,2,2],"path":"521344256552111334625314645516164552452162532416353441","wins":[6]},{"board":[2,1,0,1,5,3,0,0,0,1,0,0],"path":"22536546523132466431655626564623152143364165254252411622134536","wins":[1,2,5,6]},{"board":[1,2,4,6,0,1,0,4,0,0,0,1],"path":"6443166415436231623344611524652311314262161515","wins":[6]},{"board":[1,0,0,6,0,1,1,0,0,0,0,4],"path":"53516652163355643152134215564463221156624513463345612234161533253455","wins":[1,6]},{"board":[1,0,0,0,0,3,0,1,0,1,6,0],"path":"633412235543612412245553166422113223616544362561461451422453366422335451","wins":[1]},{"board":[0,6,2,0,0,4,0,0,1,1,1,0],"path":"543154166524652355215243654421654114352644115653361245","wins":[2,3]},{"board":[0,4,1,1,0,5,1,0,1,0,1,0],"path":"661534655122421366235113646435225236413245641316521564","wins":[2,3,4]},{"board":[0,0,3,3,0,3,0,0,2,0,1,1],"path":"4461213146353321421334451641126256553112461463554263556112245","wins":[3]},{"board":[0,0,0,5,1,1,0,0,0,4,4,1],"path":"463515336454165321245663511235332563314463361123516323","wins":[5,6]},{"board":[2,0,0,2,3,1,1,0,1,1,2,4],"path":"342516145146456511665424411621135146252462536123152432","wins":[1,5,6]},{"board":[2,0,6,1,0,0,0,1,5,0,0,0],"path":"563132154631426125364563524614364154126564214556126","wins":[4]},{"board":[1,0,3,1,3,0,1,0,2,2,0,0],"path":"45536436115213356154243244611451636521632651456133256546415432662","wins":[1]},{"board":[1,2,0,2,1,4,0,0,0,0,2,1],"path":"534153611445336546513215643214156623324554221136134551261256334","wins":[6]},{"board":[0,0,0,3,1,3,1,2,2,0,1,1],"path":"13254136552442351246415562112644365631134652416162443565122134","wins":[4,6]}]);
// END GENERATED PRACTICE POSITIONS
// Pick without replacement of the immediately preceding position. The pool was
// verified against the actual bundled table, including every legal child.
export function adultPracticeStart(previous=null,rng=Math.random){
 const key=previous?.join(','),choices=ADULT_PRACTICE_POSITIONS.filter(x=>x.board.join(',')!==key);
 return choices[Math.floor(rng()*choices.length)];
}
const names=['先手','後手'];
export const adultOpponentLevels=Object.freeze([
 {label:'入門：ランダム',detail:'選べる穴からランダムに（毎回同じ確率で）選びます。'},
 {label:'初級：連続手優先',detail:'1手で勝てる手を優先し、なければ連続手を優先します。その候補の中からランダムに選びます。どちらもなければ全合法手からランダムに選びます。'},
 {label:'中級：4手先を読む',detail:'4手先まで読み、終局の勝敗や自陣・相手の残石とゴールまでの距離を基に選びます。勝敗表による確定ではありません。'},
 {label:'上級：8手先を読む',detail:'中級と同じ評価基準で最大8手先まで読みます。探索量に上限を設け、途中までしか読めない場合は最後まで読めた深さで選びます。'},
 {label:'達人：最善手＋ミス誘導',detail:'勝敗表を基に最善手を選びます。全手が負けなら、相手の負け手の割合が最も高い手を優先します。通信の失敗や勝敗表の配信元の混雑などで表を読み込めず、最善手が確認できない場合は上級の読み（最大8手先）で代行します。'}
]);
const labels=adultOpponentLevels.map(x=>x.label);
// Adult matches alone: iterative deepening, alpha-beta and a deterministic work
// limit. Shared level 0–2 and the practice opponent retain their original policy.
export const ADULT_ADVANCED_DEPTH=ADVANCED_DEPTH, ADULT_ADVANCED_NODES=ADVANCED_NODES;
export const adultAdvancedSearch=advancedSearch;
export async function adultChooseOpponent(p,level,reader,rng=Math.random,practice=false){
 if(practice)return chooseMove(p,level,reader,rng);
 if(level===3){const {move,depth}=adultAdvancedSearch(p);return {move,exact:!move,note:move?`上級：${depth}手読み（推定）`:'終局'}}
 // The former shared level 3 is precisely the requested trap-aware table AI.
 return chooseMove(p,level===4?3:level,reader,rng);
}

export const ADULT_RANDOM_MIN=12;
// Sample a legal random walk, then select a nonterminal position within the local dense table.
// The path is a witness, in model (zero-based, mover-relative) numbering; no table reads.
export function adultRandomStart({min=ADULT_RANDOM_MIN,max=FALLBACK_MAX,previous=null,rng=Math.random}={}){
 if(!Number.isInteger(min)||!Number.isInteger(max)||min<2||max<min||max>=48)throw Error('途中盤面の石数範囲が不正です。');
 const previousKey=previous?.join(',');
 for(let attempt=0;attempt<32;attempt++){
  let board=INITIAL.slice();const path=[],candidates=[];
  while(terminal(board)===null&&sum(board)>=min){
   if(sum(board)<=max&&board.join(',')!==previousKey)candidates.push({board,path:path.slice()});
   const legal=moves(board),m=legal[Math.floor(rng()*legal.length)];path.push(m.hole);board=m.board;
  }
  if(candidates.length)return candidates[Math.floor(rng()*candidates.length)];
 }
 throw Error('途中盤面を選べませんでした。もう一度お試しください。');
}
export function adultDisplayMessage(text){return String(text??'').replaceAll('連続着手','もう一度自分の番になる手').replaceAll('着手','手').replaceAll('勝ち手','最善手')}
const fmt=n=>n.toLocaleString('ja-JP'), valueText=v=>v===1?'勝ち':v===0?'負け':'未確認', valueClass=v=>v===1?'wintext':v===0?'losstext':'unknown';
function el(tag,cls='',text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=adultDisplayMessage(text);return e}
function append(parent,...children){parent.append(...children.filter(x=>x!==null&&x!==undefined));return parent}
function replace(parent,...children){parent.replaceChildren(...children.filter(x=>x!==null&&x!==undefined));return parent}
function btn(text,fn,cls='',disabled=false){const b=el('button',cls,text);b.type='button';b.disabled=disabled;b.onclick=fn;return b}
function select(label,items,value,fn){const l=el('label','',label),s=el('select');s.setAttribute('aria-label',label);for(const [v,t] of items){const o=el('option','',t);o.value=v;s.append(o)}s.value=String(value);s.onchange=()=>fn(s.value);return append(l,s)}
function panel(title,...children){return append(el('section','panel'),title?el('h2','',title):null,...children)}
function status(text,err=false){const e=el('div','status'+(err?' error':''),text);e.setAttribute('role','status');return e}
function heading(k,title){page.append(append(el('div','view-heading'),el('h1','',title)))}
function layout(left,right){page.append(append(el('div','columns'),append(el('div','stack'),...left),append(el('div','stack'),...right)))}
const DEFAULT_TAB='play';
let active=DEFAULT_TAB,epoch=0,mountedMotion=null,mountedVictory=null,gameView=null;
const alive=(token,tab)=>epoch===token&&active===tab;
function refresh(){gameView=null;const token=++epoch;const oldFocus=document.activeElement;const keepBoardFocus=oldFocus?.matches('.board button:focus-visible,.skip-motion:focus-visible');if(mountedMotion){mountedMotion.cancel();mountedMotion=null}mountedVictory?.cancel();if(active!=='puzzles'||document.body.dataset.tab!=='puzzles')page.replaceChildren();document.body.dataset.tab=active;for(const b of nav.querySelectorAll('button')){if(b.dataset.tab===active)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current')}const recordsEntry=document.querySelector('.records-entry');if(active==='records')recordsEntry?.setAttribute('aria-current','page');else recordsEntry?.removeAttribute('aria-current');({records:renderRecords,learn:renderLearn,play:()=>renderGame(games.play,token),practice:()=>renderGame(games.practice,token),puzzles:()=>renderPuzzles(token),research:()=>renderResearch(token),results:()=>renderResults(token)})[active]();if(keepBoardFocus&&(active==='play'||active==='practice')){const target=page.querySelector('.skip-motion:not(:disabled),.board .pit:enabled');target?.focus({preventScroll:true})}}
function openTab(t){if(!['learn','play','practice','puzzles','research','results','records'].includes(t))t=DEFAULT_TAB;if(active!==t){if(t==='play'||t==='practice'){games[t].settingsOpen=false;games[t].historyOpen=false}document.querySelector('.puzzle-list-dialog[open]')?.close();if(active==='play'||active==='practice')games[active].celebrate=false;if(active==='puzzles'&&puzzle.session)puzzle.session.celebrate=false}if(active==='puzzles'&&t!=='puzzles'&&puzzle.session){puzzle.session.auto=false;puzzle.session.paused=true}active=t;refresh();window.scrollTo(0,0)}
if(nav)nav.onclick=e=>{const t=e.target.closest('button')?.dataset.tab;if(t){if(location.hash!==`#${t}`)location.hash=t;else openTab(t)}};
globalThis.window?.addEventListener('hashchange',()=>openTab(location.hash.slice(1)));
// The old permanent coverage badge is now a transient status only. Retain
// manifest checking and the 429/error notices, including the retry path.
function setTableNotice(message='',title=''){
 const e=document.querySelector('#coverage');e.textContent=message;e.title=adultDisplayMessage(title);e.hidden=!message;
}
async function coverage(){
 const busy=table.busy();if(busy){setTableNotice(busy);return}
 setTableNotice('表を確認中…');
 try{await table.manifest();setTableNotice(table.busy())}
 catch(e){setTableNotice(table.busy()||`勝敗表を読み込めません（対局可能・${FALLBACK_MAX}石以下は同梱表）`,e.message)}
}
// Presentation only. The model owns the route and final state; this expands its path into frames.
// Exported for Node tests; importing this module without a DOM does not start the UI.
export function adultOfficialHoleNumber(hole,turn=0,bottom=turn){
 if(!Number.isInteger(hole)||hole<0||hole>5)throw Error('穴番号が不正です');
 return (turn===bottom?1:8)+hole;
}
export function adultOfficialSlotNumber(slot,turn=0,bottom=turn){
 if(!Number.isInteger(slot)||slot<0||slot>13)throw Error('盤上の番号が不正です');
 if(slot<6)return adultOfficialHoleNumber(slot,turn,bottom);
 if(slot===6)return turn===bottom?7:14;
 if(slot<13)return turn===bottom?slot+1:slot-6;
 return turn===bottom?14:7;
}
export function adultOfficialPathText(start,path,bottom=0){
 const sequence=Array.isArray(path)?path.map(Number):[...String(path??'')].map(Number);
 if(!sequence.length)return '初期盤面';
 let board=validate([...start]),turn=0;const labels=[];
 for(const value of sequence){const hole=value-1;if(!Number.isInteger(hole)||hole<0||hole>5)throw Error('手順が不正です');
  labels.push(adultOfficialHoleNumber(hole,turn,bottom));const move=sow(board,hole);board=move.board;if(!move.same)turn=1-turn;
 }
 return labels.join(' → ');
}
// 長い手順の表示は、手順の全部を初期盤面から再生して番号（先手 1〜6・後手 8〜13）を決めてから、最後の n 手だけを出す。
// （12/10：最後の8手だけを初期盤面から再生していて、空の穴を選んで止まった・止まらない手順でも番号が違った）
export function adultOfficialPathTail(start,path,n,bottom=0){const text=adultOfficialPathText(start,path,bottom);return text==='初期盤面'?text:text.split(' → ').slice(-n).join(' → ')}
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
 const display=turn===bottom?p:flip(p),top=1-bottom,board=el('div','board'),playerNames=playerLabels||(relative?['手番側','相手']:names);board.setAttribute('role','group');board.setAttribute('aria-label','マンカラ盤');
 const label=(player,row,side)=>{const x=el('div','rowlabel '+side);x.style.gridRow=row;append(x,el('span','seat-light'+(turn===player?' lit':'')),el('span','',`${playerNames[player]}の陣${turn===player?' ・手番':''}`),el('span','direction',side==='top'?'←':'→'));board.append(x)};label(top,1,'top');label(bottom,4,'bottom');
 function slotToMover(player,h){return player===turn?h:h+7}
 function pit(player,h,col,row,count){const slot=slotToMover(player,h),number=player===bottom?h+1:h+8,m=values?.find(v=>v.hole===h&&player===turn);const click=onSlot?()=>onSlot(slot):onHole&&player===turn&&count>0&&(!allowedHoles||allowedHoles.includes(h))?()=>onHole(h):null;
  const b=btn('',click||(()=>{}),'pit'+(marks.includes(slot)?' mark':'')+(m?.value===1?' win':m?.value===0?' loss':''),!click);b.style.setProperty('--col',col);b.style.gridRow=row;b.dataset.slot=slot;b.dataset.player=player;b.dataset.hole=h;b.dataset.number=String(number);b.dataset.name=`${playerNames[player]}の穴${number}番`;b.dataset.evaluation=m?(m.absent?'未収録':valueText(m.value)+(m.hintRank?.rank===1?'・おすすめ':'')):'';
  const stones=el('span','stones');stones.setAttribute('aria-hidden','true');append(b,el('span','num',String(number)),stones,el('span','count'));if(m?.value===1)b.append(el('span','hole-eval',m.hintRank?.rank===1?'勝★':'勝'));else if(m?.value===0)b.append(el('span','hole-eval','負'));paintSlot(b,count);board.append(b)}
 for(let h=0;h<6;h++){pit(bottom,h,h+2,3,display[h]);pit(top,h,7-h,2,display[h+6])}
 for(const player of [top,bottom]){const slot=player===turn?6:13,number=player===bottom?7:14;const b=btn('',onSlot?()=>onSlot(slot):()=>{},'goal '+(player===bottom?'bottom-goal':'top-goal')+(marks.includes(slot)?' mark':''),!onSlot);b.dataset.slot=slot;b.dataset.player=player;b.dataset.number=String(number);b.dataset.name=`${playerNames[player]}のゴール（${number}番）`;const stones=el('span','stones');stones.setAttribute('aria-hidden','true');append(b,el('span','goal-number',String(number)),el('span','goal-label','ゴール'),stones,el('span','count'));paintSlot(b,goals[player]);board.append(b)}return board
}
// A match keeps the same physical board and buttons throughout a move. Slot
// numbers are mover-relative; player and hole are the stable physical keys.
function updateMatchBoard(board,p,turn,bottom,goals,marks,values,onHole){
 const display=turn===bottom?p:flip(p);
 for(const [side,player] of [['top',1-bottom],['bottom',bottom]]){
  const label=board.querySelector('.rowlabel.'+side);
  label.querySelector('.seat-light').classList.toggle('lit',turn===player);
  label.children[1].textContent=`${names[player]}の陣${turn===player?' ・手番':''}`;
 }
 for(const b of board.querySelectorAll('[data-slot]')){
  const player=+b.dataset.player,isPit=b.classList.contains('pit'),h=+b.dataset.hole;
  const slot=isPit?(player===turn?h:h+7):(player===turn?6:13);
  const count=isPit?display[(player===bottom?0:6)+h]:goals[player];
  const m=isPit&&player===turn?values?.find(v=>v.hole===h):null;
  b.dataset.slot=String(slot);b.classList.toggle('mark',marks.includes(slot));
  b.classList.toggle('win',m?.value===1);b.classList.toggle('loss',m?.value===0);
  const evaluation=m?(m.absent?'未収録':valueText(m.value)+(m.hintRank?.rank===1?'・おすすめ':'')):'';
  const oldEval=b.querySelector('.hole-eval');
  if(m?.value===1||m?.value===0){const text=m.value===1?(m.hintRank?.rank===1?'勝★':'勝'):'負';if(oldEval)oldEval.textContent=text;else b.append(el('span','hole-eval',text))}else oldEval?.remove();
  const enabled=!!(isPit&&onHole&&player===turn&&count>0);
  b.disabled=!enabled;b.onclick=enabled?()=>onHole(h):null;
  if(+b.dataset.count!==count){b.dataset.evaluation=evaluation;paintSlot(b,count)}
  else if(b.dataset.evaluation!==evaluation){b.dataset.evaluation=evaluation;b.setAttribute('aria-label',`${b.dataset.name}、石${count}個${evaluation?'、'+evaluation:''}`)}
 }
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
 board.classList.add('sowing');source.classList.add('lifting');handCount(0);detail.textContent=`${source.dataset.number}番の穴から石を持ち上げる`;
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
// Research views use the same projection and clock as a match. The caller
// commits the model state first; a navigation/refresh can only discard the view.
function researchExperience(){
 const hand=el('span','hand-count'),detail=el('span','motion-detail'),skip=btn('演出を飛ばす',()=>mountedMotion?.finish(),'skip-motion',true);
 const strip=append(el('div','motion-strip'),hand,detail,skip);strip.hidden=true;
 const speed=select('演出の速さ',[['slow','ゆっくり'],['normal','標準'],['fast','速い'],['instant','演出なし']],visualSettings.speed,setAdultSpeed);
 const sound=btn(visualSettings.sound?'音：オン':'音：オフ',()=>toggleAdultSound(sound));sound.setAttribute('aria-pressed',String(visualSettings.sound));
 const controls=append(el('div','controls experience-controls research-experience'),speed,sound);
 return {hand,detail,skip,strip,controls};
}
function researchSow(scope,board,experience,before,goals,turn,move,done){
 if(!allowMotion()){done();return}
 const {hand,detail,skip,strip,controls}=experience;
 // Block another move or editor operation until the projection is complete.
 for(const b of scope.querySelectorAll('button,input,select'))if(b!==skip&&!controls.contains(b))b.disabled=true;
 strip.hidden=false;skip.disabled=false;
 const view=animateAdultMove(board,hand,detail,{move,frames:adultSowFrames(before,goals,turn,move)},()=>{
  if(mountedMotion===effect)mountedMotion=null;done();
 });
 const effect={finish:view.finish,cancel:()=>{view.cancel();if(mountedMotion===effect)mountedMotion=null}};
 mountedMotion=effect;
}
const WIN_HINT_COPY='おすすめは、次に自分が選べる最善手の割合が、相手のどの返し方でも高く残る手です。最も厳しい場合の割合を優先し、同じなら平均で比べます。必要な表を読めない時や読みの範囲を超える時は順位を出しません。最短勝利を示すものではありません。';
const hintWithRanks=(acts,ranks)=>acts&&ranks?acts.map(a=>({...a,hintRank:ranks.find(r=>r.hole===a.hole)})):acts;
function hintRankingNote(acts,ranks){return acts.filter(a=>a.value===1).length>=2?el('p','note win-hint-note',ranks?'★ 1位はおすすめ（同率あり）。割合は最も厳しい場合／平均。'+WIN_HINT_COPY:WIN_HINT_COPY):null}
function requestHintRanks(holder,board,acts,rank=rankWinningHints){
 if(!holder.hintRankPromise){const promise=rank(board,acts,table).then(r=>{if(holder.hintRankPromise===promise)holder.hintRanks=r;return r});holder.hintRankPromise=promise;}
 return holder.hintRankPromise;
}
function actionList(acts,onMove,show=true,{turn=0,bottom=turn}={}){const div=el('div','actions');for(const m of acts){const number=adultOfficialHoleNumber(m.hole,turn,bottom),t=show?(m.absent?'未収録':valueText(m.value??null)):'配り先', cls=show?valueClass(m.value??null):'';const b=btn('',()=>onMove?.(m.hole),'action'+(show&&m.value===1?' win':''),!onMove);b.dataset.number=String(number);b.dataset.hole=String(m.hole);append(b,el('strong','',`穴${number}番`),append(el('div'),el('div','',{end:'終局',again:'もう一度自分の番になる手',pass:'相手へ手番'}[moveKind(m)]),el('div','small',`盤上 ${sum(m.board)}石・ゴールへ${m.goals?sum(m.goals):'—'}石`)),el('span','tag '+cls,t));if(show&&m.hintRank){const r=m.hintRank;b.dataset.hintRank=String(r.rank);b.querySelector('.small').after(el('div','win-hint-rank',`${r.rank===1?'★ おすすめ・':''}${r.rank}位　${Math.round(r.worst*100)}% / ${Math.round(r.mean*100)}%`))}if(show&&m.reason)b.title=adultDisplayMessage(m.reason);div.append(b)}return div}
function actionSummary(acts){const w=acts.filter(x=>x.value===1).length,a=acts.filter(x=>x.absent).length,u=acts.filter(x=>x.value===null&&!x.absent).length;return `${u||a?'確認できた':''}最善手 ${w} / ${acts.length} 手${u?`・未確認 ${u} 手`:''}${a?`・未収録 ${a} 手`:''}`}
function sideInfo(p){const {A,B,i}=locate(p);return `盤上 ${A+B}石 ／ 区画 (${A}, ${B}) ／ 番号 ${fmt(i)}`}
function winnerText(p,turn){const t=terminal(p);return t===null?'':`${names[t===1?turn:1-turn]}の勝ち！ 自陣の穴が空になりました。`}
// Lessons work without any fetch.
const lessons=[
 {title:'石を配る向き',text:'自分の空でない穴を選び、次の穴から番号の増える向きに1個ずつ配ります。1番の穴の4個を配ると最後はどこ？',p:[...INITIAL],h:0},
 {title:'自分のゴール',text:'3番の穴の4個を配ります。最後が自分のゴール7番なら、同じ人がもう一度穴を選べます。',p:[...INITIAL],h:2},
 {title:'相手のゴール',text:'相手の穴にも相手のゴールにも配ります。6番の穴の8個で、最後に入る場所を当てましょう。',p:[0,0,0,1,0,8,1,1,1,1,1,1],h:5},
 {title:'一周しても飛ばさない',text:'3番の穴の15個を配ると、元の穴にも石を入れてもう一周に入ります。ゴール7番と14番も通ります。',p:[0,0,15,0,0,0,1,0,0,0,0,0],h:2},
 {title:'ゴールは得点ではない',text:'自陣6穴が空になった瞬間に勝ち。6番の穴の1個を配り、最後の場所を選びましょう。',p:[0,0,0,0,0,1,2,1,0,0,0,1],h:5}
];
let lessonIndex=0,lessonAnswer=null,lessonShown=false,lessonMotion=null;
function resetLesson(i=lessonIndex){lessonIndex=i;lessonAnswer=null;lessonShown=false;lessonMotion=null;refresh()}
function showLesson(answer=null){
 if(lessonShown)return;
 const l=lessons[lessonIndex],m=sow(l.p,l.h);
 lessonAnswer=answer;lessonShown=true;
 lessonMotion=allowMotion()?{before:l.p,goals:[0,0],turn:0,move:m,frames:adultSowFrames(l.p,[0,0],0,m)}:null;
 refresh();
}
function renderLearn(){
 heading('02 / LEARN','ルール確認');
 const l=lessons[lessonIndex],m=sow(l.p,l.h),ok=lessonAnswer===m.last,motion=lessonMotion;
 const steps=el('div','lessonsteps'),short=['配る向き','自分側','相手側','一周後','勝ち方'];
 lessons.forEach((x,i)=>{const b=btn(`${i+1}. ${short[i]}`,()=>resetLesson(i));b.setAttribute('aria-label',`${i+1}. ${x.title}`);b.setAttribute('aria-current',i===lessonIndex?'true':'false');steps.append(b)});
 const b=boardView(lessonShown&&!motion?m.physical:l.p,{turn:0,bottom:0,relative:false,goals:lessonShown&&!motion?m.goals:[0,0],marks:lessonShown&&!motion?[m.last]:[l.h],onSlot:lessonShown?null:showLesson});
 const dest=m.last===6?'7番（自分のゴール）':m.last===13?'14番（相手のゴール）':m.last<6?`${m.last+1}番（自分の穴）`:`${m.last+1}番（相手の穴）`;
 const msg=motion?'石を配っています。最後の石の行き先を確かめましょう。':lessonShown?`${ok?'正解！':lessonAnswer===null?'答え：':'そこではありません。最後は'} ${dest}。${{end:'自陣が空なので勝ちです。',again:'もう一度同じ人の番です。',pass:'相手に手番が移ります。'}[moveKind(m)]}`:'最後の石が入る穴またはゴールを選んでください。';
 const hand=el('span','hand-count',motion?'手元 0 石':''),detail=el('span','motion-detail',motion?'石を配ります':lessonShown?'金色の輪：最後の石':`金色の輪の${l.h+1}番から配ります`),skip=btn('演出を飛ばす',()=>mountedMotion?.finish(),'skip-motion',!motion);skip.hidden=!motion;
 const goalAnswer=(n,slot,side)=>{const button=btn(`${n}番 ゴール`,()=>showLesson(slot),'lesson-goal-answer '+side);button.setAttribute('aria-label',`${n}番のゴールを答える`);return button};
 const stage=append(el('div','game-stage lesson-stage'),b,append(el('div','motion-strip'+(!lessonShown?' lesson-answer-strip':'')),!lessonShown?goalAnswer(14,13,'left'):null,hand,detail,skip,!lessonShown?goalAnswer(7,6,'right'):null));
 const actions=append(el('div','controls lesson-controls'),btn('答えを見る',()=>showLesson(),'',lessonShown),btn('もう一度',()=>resetLesson()),btn(lessonIndex===4?'対局に進む':'次のルール',()=>{if(lessonIndex===4)location.hash='play';else resetLesson(lessonIndex+1)},'primary'));
 const sound=btn(visualSettings.sound?'音：オン':'音：オフ',()=>toggleAdultSound(sound));sound.setAttribute('aria-pressed',String(visualSettings.sound));
 const extra=append(el('details','lesson-more'),el('summary','','演出の設定・配った順番'),append(el('div','controls experience-controls'),select('演出の速さ',[['slow','ゆっくり'],['normal','標準'],['fast','速い'],['instant','演出なし']],visualSettings.speed,setAdultSpeed),sound),el('p','note',lessonShown&&!motion?'配った順番：'+m.path.map(s=>s===6?'7番（自分のゴール）':s===13?'14番（相手のゴール）':s<6?`${s+1}番（自分の陣）`:`${s+1}番（相手の陣）`).join(' → '):'答えを選ぶと、石を配った順番も確認できます。'));
 const source=el('a','','公益財団法人 日本レクリエーション協会「マンカラ・ベーシック」の遊び方（PDF）');source.href='https://recreation.or.jp/WP_ORJP/wp-content/uploads/mancala_basic.pdf';source.rel='noopener noreferrer';
 const main=panel(null,steps,el('p','lessonrule',l.text),stage,status(msg,!motion&&lessonAnswer!==null&&!ok),actions,extra);main.classList.add('lesson-panel');
 layout([main],[panel('5つの決まり',...['初期盤面は各穴4個。先手から始めます。','自分の穴を1つ選び、全部を反時計回りに1個ずつ配る。','両方のゴールにも配る。元の穴も飛ばさない。','最後がどちらかのゴールなら、終局していなければもう一度自分の番。','自陣が空になった人が、その場で勝つ。ゴールの数は得点ではない。'].map(x=>el('p','',x))),panel('穴とゴールの番号',el('p','','手前の穴は左から1〜6番、右のゴールは7番。奥の穴は右から8〜13番、左のゴールは14番です。番号は石を配る向きに沿って増えます。')),panel('出典と次にできること',el('p','','このサイトは、次の遊び方に基づいています。'),source,el('p','note','特定の団体・製品の公式サイトではありません。'),append(el('div','controls'),btn('対局へ',()=>location.hash='play','primary'),btn('最善手クイズへ',()=>location.hash='puzzles')))]);
 page.querySelector('.columns').classList.add('learn-columns');
 if(motion){const view=animateAdultMove(b,hand,detail,motion,()=>{if(lessonMotion!==motion)return;lessonMotion=null;refresh()});mountedMotion={finish:view.finish,cancel:()=>{view.cancel();if(lessonMotion===motion)lessonMotion=null}}}
}
function makeGame(practice=false){return {practice,board:[...INITIAL],start:[...INITIAL],turn:0,initialTurn:0,human:0,level:practice?4:0,nextHuman:0,nextLevel:practice?4:0,hint:practice?'ask':'ask',show:false,history:[],goals:[0,0],rev:0,pending:null,checking:false,note:'',aiNote:'',data:null,mark:[],motion:null,event:'start'}}
// Only the ordinary match is saved. The record is written after a committed
// move, never from animation or a pending AI request. Replay reconstructs the
// board, absolute goals, current turn and undo history from one source of truth.
export const ADULT_MATCH_STORAGE_KEY='mancala-adult-match-v1';
export function adultMatchRecord(g){return {version:1,rules:'mancala-basic-48',start:g.start,initialTurn:g.initialTurn,human:g.human,level:g.level,moves:g.history.map(x=>x.hole+1)}}
export function adultRestoreMatch(j){
 if(!j||j.version!==1||j.rules!=='mancala-basic-48'||![0,1].includes(j.human)||!Number.isInteger(j.level)||j.level<0||j.level>=labels.length||!Array.isArray(j.moves)||j.moves.some(h=>!Number.isInteger(h)||h<1||h>6))throw Error('対局の続きの形式が違います');
 const r=replay(j.start,j.initialTurn,j.moves.map(h=>h-1));
 if(terminal(r.board)!==null)throw Error('終局済みの対局です');
 const goals=[0,0],history=r.history.map(s=>{const entry={board:s.board,turn:s.turn,hole:s.move.hole,goals:goals.slice()};goals[s.turn]+=s.move.goals[0];goals[1-s.turn]+=s.move.goals[1];return entry});
 const last=r.history.at(-1)?.move;
 return {start:j.start.slice(),initialTurn:j.initialTurn,human:j.human,nextHuman:j.human,level:j.level,nextLevel:j.level,board:r.board,turn:r.turn,goals,history,mark:last?[last.same?last.last:(last.last+7)%14]:[],event:'resume'};
}
function clearMatchRecord(g){if(!g.practice)try{localStorage.removeItem(ADULT_MATCH_STORAGE_KEY)}catch{/* Storage is optional. */}}
function saveMatchRecord(g){if(g.practice)return;if(terminal(g.board)!==null){clearMatchRecord(g);return}try{localStorage.setItem(ADULT_MATCH_STORAGE_KEY,JSON.stringify(adultMatchRecord(g)))}catch{/* Play remains available if storage is disabled or full. */}}
function restoreMatch(g){try{const raw=localStorage.getItem(ADULT_MATCH_STORAGE_KEY);if(raw)Object.assign(g,adultRestoreMatch(JSON.parse(raw)))}catch{clearMatchRecord(g)}}
const games={play:makeGame(),practice:makeGame(true)};
function resetGame(g,p=INITIAL,turn=0){clearMatchRecord(g);g.board=validate([...p]);g.start=g.board.slice();g.initialTurn=turn;g.turn=turn;g.history=[];g.goals=[0,0];g.rev++;g.pending=null;g.checking=false;g.show=false;g.note='';g.aiNote='';g.data=null;g.mark=[];g.motion=null;g.celebrate=false;g.event='start';refresh()}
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
 g.rev++;g.pending=null;g.checking=false;g.data=null;g.show=false;saveMatchRecord(g);updateGameView(g);
}
async function humanMove(g,h){if(g.turn!==g.human||g.pending||g.checking||g.motion||terminal(g.board)!==null||!g.board[h])return;const m=sow(g.board,h);if(!g.practice){g.note='';commit(g,m);return}
 const rev=g.rev;g.checking=true;g.note='勝ち筋を維持できるか確認中…';refresh();const acts=await table.actions(g.board);if(g.rev!==rev)return;g.checking=false;const chosen=acts.find(a=>a.hole===h);if(chosen.value===0&&acts.some(a=>a.value===1)){const number=adultOfficialHoleNumber(h,g.turn,g.human);g.note=`${number}番は勝ち筋を失う手です。最善手：${acts.filter(a=>a.value===1).map(a=>`${adultOfficialHoleNumber(a.hole,g.turn,g.human)}番`).join('、')}。盤面を変えずにやり直せます。`;g.show=true;g.data={rev,acts};if(active==='practice')refresh();return}
 g.note=chosen.value===null?`勝ち筋を維持できるか未確認です。${chosen.reason}`:chosen.value===1?'勝ち筋を維持しました。':'この局面の選択は負けと確定しています。';if(active==='practice')commit(g,m);else{g.note='操作を中断しました。';g.rev++;g.data=null}}
function undo(g){if(!g.history.length)return;let idx=g.history.length-1;while(idx>=0&&g.history[idx].turn!==g.human)idx--;if(idx<0)idx=0;const s=g.history[idx];g.board=s.board;g.turn=s.turn;g.goals=s.goals;g.history=g.history.slice(0,idx);g.rev++;g.pending=null;g.checking=false;g.data=null;g.note='1手戻しました。';g.aiNote='';g.show=false;g.motion=null;g.mark=[];g.celebrate=false;g.event='undo';saveMatchRecord(g);refresh()}
function scheduleAI(g){const tab=g.practice?'practice':'play';if(active!==tab||terminal(g.board)!==null||g.turn===g.human||g.pending||g.checking||g.motion)return;const rev=g.rev,pending={rev};g.pending=pending;setTimeout(async()=>{if(g.pending!==pending||g.rev!==rev)return;try{const result=await adultChooseOpponent(g.board,g.level,table,Math.random,g.practice);if(g.pending!==pending||g.rev!==rev)return;g.pending=null;if(active!==tab)return;g.aiNote=adultDisplayMessage(result.note);if(result.move)commit(g,result.move)}catch(e){if(g.pending===pending&&g.rev===rev){g.pending=null;g.note='相手の処理に失敗：'+e.message;if(active===tab){const fallback=g.level===4?advancedFallback(g.board):null,m=fallback?.move??moves(g.board)[0];if(m){g.aiNote=fallback?fallback.note:'代行：最初の合法手';commit(g,m)}}}}},180)}
function scrollMatch(){
 if(!window.matchMedia('(max-width: 900px)').matches)return;
 const stage=page.querySelector('.game-stage'),rect=stage?.getBoundingClientRect();
 // Leave the start buttons in place when the board is already visible.
 if(rect&&(rect.top<0||rect.bottom>window.innerHeight))stage.scrollIntoView({block:'start',behavior:'instant'});
}
function updateGameView(g){if(gameView?.g===g&&alive(gameView.token,g.practice?'practice':'play'))gameView.update();else refresh()}
// Presentation preferences are independent of the committed match and quiz records.
const GAME_SETTINGS_KEY='mancala-adult-game-settings-v1';
const gameSpeeds=[['slow','ゆっくり'],['normal','標準'],['fast','速い'],['instant','演出なし']];
const gameHints=[['always','常に'],['ask','求めた時だけ'],['off','なし']];
function saveGameSettings(){try{localStorage.setItem(GAME_SETTINGS_KEY,JSON.stringify({nextHuman:games.play.nextHuman,nextLevel:games.play.nextLevel,speed:visualSettings.speed,sound:visualSettings.sound,playHint:games.play.hint,practiceHint:games.practice.hint}))}catch{/* Storage is optional. */}}
function restoreGameSettings(){try{
 const saved=JSON.parse(localStorage.getItem(GAME_SETTINGS_KEY)||'null');if(!saved)return;
 if([0,1].includes(saved.nextHuman))games.play.nextHuman=saved.nextHuman;
 if(Number.isInteger(saved.nextLevel)&&saved.nextLevel>=0&&saved.nextLevel<labels.length)games.play.nextLevel=saved.nextLevel;
 if(gameSpeeds.some(([v])=>v===saved.speed))visualSettings.speed=saved.speed;
 if(typeof saved.sound==='boolean')visualSettings.sound=saved.sound;
 for(const [g,v] of [[games.play,saved.playHint],[games.practice,saved.practiceHint]])if(gameHints.some(([key])=>key===v))g.hint=v;
 }catch{/* Invalid or unavailable preferences leave defaults unchanged. */}}
function renderGame(g,token){
 const tab=g.practice?'practice':'play';if(g.practice)heading('03 / TRAINING','勝ち筋練習');else page.append(append(el('div','match-heading'),el('h1','','対局')));
 const summary=el('summary','match-settings-summary');
 const updateSettingsSummary=()=>{summary.replaceChildren(el('strong','','設定'),el('span','match-setting-values',[g.practice?'':`次の対局：${names[g.nextHuman]}・${labels[g.nextLevel].split('：')[0]}`,`演出：${gameSpeeds.find(([v])=>v===visualSettings.speed)[1]}`,`音：${visualSettings.sound?'オン':'オフ'}`,`ヒント：${gameHints.find(([v])=>v===g.hint)[1]}`].filter(Boolean).join(' / ')))};
 const settingChanged=()=>{saveGameSettings();updateSettingsSummary()};
 const settingsControls=el('div','controls match-controls');if(!g.practice){
  append(settingsControls,select(`次の自分の手番（今：${names[g.human]}）`,[[0,'先手'],[1,'後手']],g.nextHuman,v=>{g.nextHuman=+v;settingChanged()}),
   select(`次の対局相手（今：${labels[g.level].split('：')[0]}）`,labels.map((x,i)=>[i,x]),g.nextLevel,v=>{g.nextLevel=+v;settingChanged()}));
 }
 const controls=el('div','controls match-primary-controls');
 controls.append(btn('新規対局開始',()=>startGame(g),'primary'),g.practice?btn('練習用の盤面',()=>{const selected=adultPracticeStart(g.lastPracticeStart);g.lastPracticeStart=selected.board;startGame(g,selected.board)}):btn('途中盤面から開始',()=>{
  let selected;try{selected=adultRandomStart({previous:g.lastRandomStart})}catch(e){g.note=e.message;refresh();return}
  g.lastRandomStart=selected.board.slice();startGame(g,selected.board);
 }));
 const initial=g.motion,boardNode=boardView(initial?initial.before:g.board,{turn:initial?initial.turn:g.turn,bottom:g.human,relative:false,goals:initial?initial.goals:g.goals});
 const boardHolder=append(el('div','board-holder'),boardNode);
 const meta=append(el('div','meta match-meta'),el('strong'),el('span'));meta.setAttribute('role','status');
 const emblem=el('span','event-dot');emblem.setAttribute('aria-hidden','true');
 const eventText=el('span','event-text'),event=append(el('div','game-event'),emblem,eventText);event.setAttribute('role','status');
 const hand=el('span','hand-count'),detail=el('span','motion-detail'),skip=btn('演出を飛ばす',()=>mountedMotion?.finish(),'skip-motion',true);
 const strip=append(el('div','motion-strip'),hand,detail,skip);
 const speed=select('演出の速さ',gameSpeeds,visualSettings.speed,v=>{setAdultSpeed(v);settingChanged()});
 const sound=btn(visualSettings.sound?'音：オン':'音：オフ',()=>{toggleAdultSound(sound);settingChanged()});sound.setAttribute('aria-pressed',String(visualSettings.sound));
 const stage=append(el('div','game-stage'),meta,event,boardHolder,strip,append(el('div','stage-key'),el('span','','● 金色の縁＝最後の石'),el('span','','緑の縁＝最善手（ヒント時）')));
 const history=el('div','history');let historyCount=0;
 const feedback=status('');feedback.classList.add('game-feedback');const aiNote=el('p','note'),undoButton=btn('1手戻す',()=>undo(g));
 const hints=el('div','match-hints'),hintMode=select('ヒント表示',gameHints,g.hint,v=>{g.hint=v;g.show=false;g.settingsOpen=true;settingChanged();refresh()}),hintButton=btn('ヒントを表示',()=>{const show=g.hint==='always'||(g.hint==='ask'&&g.show);g.show=!show;g.hint='ask';hintMode.querySelector('select').value='ask';settingChanged();refresh()}),retry=btn('再取得',()=>{g.data=null;coverage();refresh()});
 controls.append(undoButton,hintButton);
 append(settingsControls,speed,sound,hintMode);updateSettingsSummary();
 const settings=append(el('details','panel match-settings'),summary,settingsControls,motionQuery?.matches?el('p','small','端末の設定により配る動きを省略します。'):null);
 settings.open=!!g.settingsOpen;settings.ontoggle=()=>{if(settings.isConnected)g.settingsOpen=settings.open};
 const historyPanel=append(el('details','panel match-history'),el('summary','','手の記録'),history);
 historyPanel.open=!!g.historyOpen;historyPanel.ontoggle=()=>{if(historyPanel.isConnected)g.historyOpen=historyPanel.open};
 layout([panel(null,stage,controls,feedback,aiNote,hints,append(el('div','match-hint-retry'),retry))], [settings,historyPanel,g.practice?null:append(el('details','panel match-explanation'),el('summary','','強さの違い'),append(el('div','opponent-level-guide'),append(el('ul'),...adultOpponentLevels.map(x=>append(el('li'),el('strong','',x.label.split('：')[0]+'：'),el('span','',x.detail)))),el('p','note',`途中盤面から開始：初期盤面から合法手をランダムに進め、${ADULT_RANDOM_MIN}〜${FALLBACK_MAX}石の非終局を選びます。盤面の一様抽出ではありません。その盤面の手番側を新しい対局の先手とし、両ゴールは0から数えます。`)))]);
 page.querySelector('.columns')?.classList.add('game-columns');
 let restoreBoardFocus=false;
 const update=()=>{
  const motion=g.motion,over=terminal(g.board)!==null,human=g.turn===g.human&&!over&&!g.checking&&!g.pending&&!motion,show=g.hint==='always'||(g.hint==='ask'&&g.show),known=!motion&&show&&g.data?.rev===g.rev?hintWithRanks(g.data.acts,g.data.hintRanks):null;
  const turnNow=motion?motion.turn:g.turn,thinking=!motion&&!over&&g.turn!==g.human,kind=motion?'sowing':over?'end':g.checking?'checking':thinking?'thinking':g.event;
  const msg=motion?`${names[turnNow]}が石を配る（${turnNow===g.human?'あなた':'相手'}）`:over?winnerText(g.board,g.turn):g.checking?'選んだ手を確認中…':`${names[g.turn]}の手番（${g.turn===g.human?'あなた':'相手'}）`;
  const won=over&&(terminal(g.board)===1?g.turn:1-g.turn)===g.human;
  const signal=motion?'石を配っています':over?won?'あなたの勝ち':'相手の勝ち':g.checking?'勝敗を照合中':thinking?g.event==='pass'?'手番交代 · 相手が考えています':'相手が考えています':g.event==='again'?'もう一度自分の番':g.event==='pass'?'手番交代':g.event==='start'?'対局開始':g.event==='undo'?'1手戻しました。':g.event==='resume'?'途中の対局を再開':'穴を選択';
  const focus=document.activeElement;
  if(motion)restoreBoardFocus=focus?.matches('.board button:focus-visible');
  else restoreBoardFocus=restoreBoardFocus||focus?.matches('.skip-motion:focus-visible');
  stage.className='game-stage '+(over&&!motion?'finished '+(won?'victory':'defeat'):!motion&&g.event==='start'?'opening':'');
  meta.children[0].textContent=msg;meta.children[1].textContent=`盤上 ${sum(motion?motion.before:g.board)}石 / ${g.history.length}手`;
  emblem.className=over&&!motion?'result-emblem':'event-dot';event.className='game-event '+kind;eventText.textContent=signal;
  hand.textContent=motion?'手元 0 石':'';delete hand.dataset.remaining;detail.textContent=motion?'石を配ります':g.mark.length?'金色の輪：最後の石':'下段があなたの陣';skip.disabled=!motion;skip.hidden=!motion;
  updateMatchBoard(boardNode,motion?motion.before:g.board,turnNow,g.human,motion?motion.goals:g.goals,motion?[]:g.mark,known,human?h=>humanMove(g,h):null);
  // Append only the new history entry, not the whole record or sidebar.
  if(!historyCount)history.textContent=g.history.length?'':'まだ手を選んでいません。';
  for(let i=historyCount;i<g.history.length;i++){const s=g.history[i];history.append(el('span','',`${i+1}. ${names[s.turn]} ${adultOfficialHoleNumber(s.hole,s.turn,g.human)}番`))}historyCount=g.history.length;
  feedback.hidden=!g.note;feedback.textContent=adultDisplayMessage(g.note);feedback.classList.toggle('error',g.note.includes('未確認')||g.note.includes('勝ち筋を失う'));
  aiNote.hidden=!g.aiNote;aiNote.textContent=g.aiNote?`相手の直前の判断：${g.aiNote}`:'';undoButton.disabled=!g.history.length;
  hintButton.textContent=show?'答えを隠す':'ヒントを表示';hintButton.disabled=g.hint==='off'||over||!!motion;retry.hidden=!show||!!motion;
  const fill=(acts,ranks)=>{const ranked=hintWithRanks(acts,ranks);hints.replaceChildren(el('p','',actionSummary(acts)),actionList(ranked,human?h=>humanMove(g,h):null,true,{turn:g.turn,bottom:g.human}));const explanation=hintRankingNote(acts,ranks);if(explanation)hints.append(explanation);for(const reason of new Set(acts.map(x=>x.reason).filter(x=>x?.includes('表の置き場が混んでいます')||x?.includes('同梱表で確定'))))hints.append(el('p','note',reason));if(acts.some(x=>x.value===null))hints.append(el('p','note','未確認は勝ち負けのどちらでもありません。表を取得できない局面でも対局は続けられます。'));updateMatchBoard(boardNode,g.board,g.turn,g.human,g.goals,g.mark,ranked,human?h=>humanMove(g,h):null)};
  const displayHints=data=>{
   const {acts,hintRanks}=data;
   fill(acts,hintRanks);
   const pending=hintRanks===undefined&&acts.filter(a=>a.value===1).length>=2;
   hints.dataset.hintRankState=pending?'pending':hintRanks?'ready':'unavailable';
   if(!pending)return;
   requestHintRanks(data,g.board,acts,rankMatchHints).then(r=>{
    if(!alive(token,tab)||g.data!==data||g.rev!==data.rev||g.motion||!(g.hint==='always'||(g.hint==='ask'&&g.show)))return;
    if(r)fill(acts,r);
    hints.dataset.hintRankState=r?'ready':'unavailable';
   });
  };
  hints.dataset.hintRankState=show&&!motion?'pending':'hidden';
  if(motion)replace(hints,el('p','small','配り終えてから勝敗を確認できます。'));else if(show){if(known)displayHints(g.data);else{replace(hints,el('p','small','勝敗表を読み込み中…'));const rev=g.rev;table.actions(g.board).then(acts=>{if(g.rev===rev&&alive(token,tab)&&!g.motion){g.data={rev,acts};displayHints(g.data)}})}}else replace(hints,over?el('p','small','対局は終了しました。'):null);
  if(motion){
   const view=animateAdultMove(boardNode,hand,detail,motion,()=>{if(g.motion!==motion)return;g.motion=null;mountedMotion=null;update()});
   mountedMotion={finish:view.finish,cancel:()=>{view.cancel();if(g.motion===motion)g.motion=null}};
  }else{
   if(restoreBoardFocus&&(document.activeElement===document.body||document.activeElement===skip||document.activeElement?.closest('.board'))){boardNode.querySelector('.pit:enabled')?.focus({preventScroll:true})}restoreBoardFocus=false;
   showVictory(stage,g);scheduleAI(g);
  }
 };
 gameView={g,token,update};update();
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
 if(terminal(s.board)!==null)throw Error('終局後の手');
 const m=sow(s.board,h),goals=s.goals.slice(),a=s.acts?.find(x=>x.hole===h);
 goals[s.turn]+=m.goals[0];goals[1-s.turn]+=m.goals[1];
 return {board:m.board,turn:m.same?s.turn:1-s.turn,goals,mark:[m.same?m.last:(m.last+7)%14],acts:null,entry:{hole:h,turn:s.turn,value:a?.value??null,reason:a?.reason||'表は未確認',kind:moveKind(m),source}};
}
const puzzle={level:1,nextLevel:1,index:0,session:null,study:null};
const puzzleStorageKey='mancala-adult-solved-v1';
const puzzleKey=p=>`${p.id}:${p.board.join(',')}`;
const solvedPuzzles=new Set();
try{const saved=JSON.parse(globalThis.localStorage?.getItem(puzzleStorageKey)||'[]');if(Array.isArray(saved))for(const key of saved)if(typeof key==='string')solvedPuzzles.add(key)}catch{/* Storage is optional. */}
function markPuzzleSolved(p){solvedPuzzles.add(puzzleKey(p));try{localStorage.setItem(puzzleStorageKey,JSON.stringify([...solvedPuzzles]))}catch{/* Play remains available. */}}
// Portable adult-only envelope. Existing live storage formats are unchanged.
export const ADULT_SOLVED_STORAGE_KEY=puzzleStorageKey;
const ADULT_RECORD_KIND='mancala-adult-record',ADULT_RECORD_LIMIT=1000000;
export function parseAdultRecord(text){
 if(typeof text!=='string'||text.length>ADULT_RECORD_LIMIT)throw Error('記録の形式または大きさが不正です。');
 const j=JSON.parse(text);
 if(!j||j.kind!==ADULT_RECORD_KIND||j.version!==1||j.rules!=='mancala-basic-48'||!Array.isArray(j.solved)||!Object.hasOwn(j,'match'))throw Error('大人向けの記録ではありません。');
 const seen=new Set();
 for(const key of j.solved){
  if(typeof key!=='string'||!/^L[123]-[0-9]+:(?:[0-9]+,){11}[0-9]+$/.test(key)||seen.has(key))throw Error('クイズの記録が不正です。');
  const board=validate(key.split(':')[1].split(',').map(Number));
  if(terminal(board)!==null||key.split(':')[1]!==board.join(','))throw Error('クイズの盤面が不正です。');seen.add(key);
 }
 let match=null;if(j.match!==null){const restored=adultRestoreMatch(j.match);match=adultMatchRecord(restored)}
 return {kind:ADULT_RECORD_KIND,version:1,rules:'mancala-basic-48',solved:[...seen],match};
}
export function exportAdultRecord(solved,match){return JSON.stringify(parseAdultRecord(JSON.stringify({kind:ADULT_RECORD_KIND,version:1,rules:'mancala-basic-48',solved:[...solved],match})),null,2)}
// Validate before touching either key. If a storage write fails, restore the old
// values; no in-memory state is changed before both writes succeed.
export function replaceAdultRecord(storage,text){
 const candidate=parseAdultRecord(text),keys=[puzzleStorageKey,ADULT_MATCH_STORAGE_KEY],old=keys.map(k=>storage.getItem(k));
 try{storage.setItem(keys[0],JSON.stringify(candidate.solved));if(candidate.match===null)storage.removeItem(keys[1]);else storage.setItem(keys[1],JSON.stringify(candidate.match))}
 catch(e){let restored=true;for(let i=0;i<keys.length;i++)try{if(old[i]===null)storage.removeItem(keys[i]);else storage.setItem(keys[i],old[i])}catch{restored=false}throw Error(restored?'保存できませんでした。元の記録を維持しました。':'保存に失敗しました。記録の復元もできなかったため、書き出した記録を保管してください。')}
 return candidate;
}
function adultRecordPanel(section){
 const message=el('p','adult-transfer-status');message.setAttribute('role','status');
 const exported=el('textarea');exported.readOnly=true;exported.rows=4;exported.spellcheck=false;exported.setAttribute('aria-label','書き出した記録');exported.hidden=true;
 const pasted=el('textarea');pasted.rows=4;pasted.spellcheck=false;pasted.placeholder='コピーした記録を貼り付ける';pasted.setAttribute('aria-label','読み込む記録');
 const file=el('input');file.type='file';file.accept='.json,application/json,text/plain';file.setAttribute('aria-label','記録ファイルを選ぶ');
 const preview=el('div','adult-transfer-preview');preview.hidden=true;preview.setAttribute('role','region');preview.setAttribute('aria-label','置き換える前の確認');let candidate=null,request=0;
 const snapshot=()=>{const raw=localStorage.getItem(ADULT_MATCH_STORAGE_KEY);return exportAdultRecord(solvedPuzzles,raw===null?null:JSON.parse(raw))};
 const download=()=>{try{const url=URL.createObjectURL(new Blob([snapshot()],{type:'application/json'})),a=el('a');a.href=url;a.download='mancala-adult-record.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);message.textContent='記録を書き出しました。'}catch(e){message.textContent='書き出し失敗：'+e.message}};
 const copy=async()=>{try{const text=snapshot();exported.value=text;exported.hidden=false;try{await navigator.clipboard.writeText(text);message.textContent='記録をコピーしました。'}catch{exported.focus();exported.select();message.textContent='記録の文字を選択しました。コピーして保管してください。'}}catch(e){message.textContent='書き出し失敗：'+e.message}};
 const clear=()=>{candidate=null;preview.hidden=true;preview.replaceChildren()};
 function inspect(text){clear();try{const next=parseAdultRecord(text);candidate=next;const match=next.match?adultRestoreMatch(next.match):null;
  const currentSaved=localStorage.getItem(ADULT_MATCH_STORAGE_KEY);
  const currentMatch=currentSaved?adultRestoreMatch(JSON.parse(currentSaved)):null;
  const describe=m=>m?`${labels[m.level]}・${m.human===0?'先手':'後手'}・${m.history.length}手・盤上${sum(m.board)}石・${m.turn===m.human?'あなた':'相手'}の手番`:'なし';
  preview.hidden=false;append(preview,el('h3','','置き換える前の確認'),el('p','',`今の正解記録：${solvedPuzzles.size}問 ／ 読み込む正解記録：${next.solved.length}問`),el('p','',`今の途中の対局：${describe(currentMatch)}`),el('p','',`読み込む途中の対局：${describe(match)}`),match?boardView(match.board,{turn:match.turn,bottom:match.human,relative:false,goals:match.goals}):null,el('p','note','正解記録と途中の対局を置き換えます。合算はしません。'),append(el('div','controls'),btn('やめる',()=>{clear();message.textContent='読み込みをやめました。'}),btn('この記録に置き換える',()=>{
   if(candidate!==next)return;
   try{const imported=replaceAdultRecord(localStorage,JSON.stringify(next));
    const old=games.play;old.rev++;old.pending=null;old.motion=null;const fresh=makeGame();if(imported.match)Object.assign(fresh,adultRestoreMatch(imported.match));games.play=fresh;
    solvedPuzzles.clear();for(const key of imported.solved)solvedPuzzles.add(key);
    clear();message.textContent='記録を読み込みました。';
    if(active==='play'||active==='puzzles')refresh();
   }catch(e){message.textContent='読み込み失敗：'+e.message}
  },'primary')));message.textContent='まだ置き換えていません。内容を確認してください。';
 }catch(e){clear();message.textContent='読み込み失敗：'+e.message}}
 file.onchange=async()=>{const id=++request,selected=file.files?.[0];clear();if(!selected)return;pasted.value='';exported.hidden=true;try{if(selected.size>ADULT_RECORD_LIMIT)throw Error('記録が大きすぎます。');const text=await selected.text();if(id===request)inspect(text)}catch(e){if(id===request)message.textContent='読み込み失敗：'+e.message}finally{file.value=''}};
 pasted.oninput=()=>{request++;clear();message.textContent=''};
 append(section,el('p','','最善手クイズの正解記録と途中の対局を、別の端末やブラウザーへ移せます。演出の設定や子ども向けの記録は含みません。処理は端末内だけで行い、どこにも送りません。'),append(el('div','controls'),btn('ファイルに書き出す',download),btn('文字をコピーする',copy)),exported,el('h3','','記録を読み込む'),el('p','','今の記録は読み込んだ記録に置き換わります。先に書き出しておくと安心です。'),append(el('label','','記録ファイルを選ぶ'),file),pasted,btn('貼り付けた記録を確認する',()=>{request++;inspect(pasted.value)}),message,preview);
}
function openPuzzleList(all){
 const dialog=el('dialog','puzzle-list-dialog');dialog.setAttribute('aria-label','問題一覧');
 const filter=el('input');filter.type='checkbox';const body=el('div','puzzle-list-body');
 const close=btn('閉じる',()=>dialog.close());
 function draw(){body.replaceChildren();for(const [level,label] of puzzleLevels){
  const ps=all.filter(p=>p.level===level),solved=ps.filter(p=>solvedPuzzles.has(puzzleKey(p))).length;
  const grid=el('div','puzzle-list-grid');ps.forEach((p,i)=>{const done=solvedPuzzles.has(puzzleKey(p));if(filter.checked&&done)return;
   const b=btn(`${i+1}${done?' ✓':''}`,()=>{dialog.close();puzzle.level=level;puzzle.nextLevel=level;puzzle.index=i;puzzle.session=null;refresh()},done?'is-solved':'');
   b.setAttribute('aria-label',`${label} 第${i+1}問${done?'（正解済み）':'（未正解）'}`);b.dataset.problemId=p.id;b.dataset.solved=String(done);if(level===puzzle.level&&i===puzzle.index)b.setAttribute('aria-current','true');grid.append(b)});
  body.append(append(el('section'),el('h3','',`${label}　${solved}/${ps.length}問 正解`),grid.childElementCount?grid:el('p','small','該当する問題はありません。')))
 }}
 filter.onchange=draw;dialog.addEventListener('close',()=>dialog.remove());
 append(dialog,append(el('div','puzzle-list-header'),el('h2','','問題一覧'),close),append(el('label','puzzle-filter'),filter,el('span','','未正解の問題だけ表示')),el('p','small','最初の一手を自分で選んで正解すると ✓ が付きます。記録はこの端末のブラウザーに保存されます。'),body);
 draw();document.body.append(dialog);dialog.showModal();
}
const puzzleLevels=[[1,'入門・終盤'],[2,'初級・選択肢多め'],[3,'中級以上・最善手1つ']];
function previousPuzzle(ps){
 puzzle.index=(puzzle.index+Math.max(1,ps.length)-1)%Math.max(1,ps.length);puzzle.session=null;refresh();
}
function nextPuzzle(ps){
 if(puzzle.nextLevel!==puzzle.level){puzzle.level=puzzle.nextLevel;puzzle.index=0}
 else puzzle.index=(puzzle.index+1)%Math.max(1,ps.length);
 puzzle.session=null;refresh();
}
// Research starts may be losing positions or have all winning moves. They are
// not quiz questions, and their root values come from the published analysis.
function newPuzzle(p){return {id:p.id,problem:p,states:[p.study?{board:validate(p.board),turn:p.turn,goals:p.goals.slice(),mark:[],acts:p.actions??researchActions(p.board,p.winning),entry:null}:adultPuzzleRoot(p)],cursor:0,hints:false,auto:false,paused:!!p.study,motion:null}}
function startResearchStudy(p,winning,{seat=1,goals=[0,0],human=seat,title='研究局面',quiz=false,actions=null}={}){
 const turn=seat===human?0:1, labels=seat===0?['あなた','相手']:[`あなた（${names[human-1]}）`,`相手（${names[2-human]}）`];
 puzzle.study={id:'研究：'+title,study:true,quiz,board:p.slice(),winning,actions,turn,goals:human===2?[goals[1],goals[0]]:goals.slice(),labels};puzzle.session=null;location.hash='puzzles';
}
function puzzleCurrent(s){return s.states[s.cursor]}
function puzzleJump(s,index){s.auto=false;s.paused=true;s.motion=null;s.celebrate=false;s.cursor=index;refresh()}
function puzzleMove(s,h,source,animate=true){
 if(active!=='puzzles'||puzzle.session!==s||s.motion)return;
 const before=puzzleCurrent(s);if(terminal(before.board)!==null||!before.board[h])return;
 const m=sow(before.board,h),after=adultPuzzleAdvance(before,h,source);
 if(!puzzle.study&&s.cursor===0&&source==='manual'&&after.entry.value===1)markPuzzleSolved(s.problem);
 s.states.splice(s.cursor+1);s.states.push(after);s.cursor++;
 s.celebrate=terminal(after.board)!==null&&(terminal(after.board)===1?after.turn:1-after.turn)===0;
 if(animate&&allowMotion())s.motion={before:before.board,goals:before.goals,turn:before.turn,move:m,frames:adultSowFrames(before.board,before.goals,before.turn,m)};
 refresh();
}
function renderPuzzles(token){
 let host=page.querySelector('.puzzle-host');
 if(!host){heading('04 / PUZZLES','最善手クイズ');host=el('div','stack puzzle-host');page.append(host);host.append(panel(null,el('p','small','問題を読み込み中…')));}
 (puzzle.study?Promise.resolve({puzzles:[]}):content('puzzles')).then(data=>{
  if(!alive(token,'puzzles'))return;
  const ps=data.puzzles.filter(x=>x.level===puzzle.level),p=puzzle.study||ps[puzzle.index%Math.max(1,ps.length)];
  const controls=p.study?append(el('div','controls puzzle-selection'),btn('研究結果へ戻る',()=>{puzzle.study=null;puzzle.session=null;location.hash='results'}),btn('通常の問題へ',()=>{puzzle.study=null;puzzle.session=null;refresh()})):append(el('div','controls puzzle-selection'),select('問題の難度',puzzleLevels,puzzle.level,v=>{puzzle.level=puzzle.nextLevel=+v;puzzle.index=0;puzzle.session=null;refresh()}));
  if(!p){host.replaceChildren(panel(null,controls,status('この難度の問題はまだありません。別の難度を選んでください。'),btn('次の問題',()=>nextPuzzle(ps),'primary')));return}
  const s=puzzle.session?.id===p.id?puzzle.session:(puzzle.session=newPuzzle(p));
  const pos=puzzleCurrent(s),motion=s.motion,over=terminal(pos.board)!==null,acts=pos.acts,best=adultPuzzleBest(acts),root=s.cursor===0;
  const current=()=>alive(token,'puzzles')&&puzzle.session===s&&puzzleCurrent(s)===pos;
  if(over&&!motion)s.auto=false;
  const winner=over?(terminal(pos.board)===1?pos.turn:1-pos.turn):null;
  const first=s.cursor?s.states[1].entry:null;
  const verdict=p.study&&!p.quiz?(first?`最初の${adultOfficialHoleNumber(first.hole,first.turn,0)}番：手を選んだ側から見て${valueText(first.value)}（表の値）。`:'研究結果の局面です。自由に手を試せます。'):first?`最初の${adultOfficialHoleNumber(first.hole,first.turn,0)}番：${first.value===1?'正解！ 勝ち筋を維持する手です。':first.value===0?'不正解：負けと確定した手です。相手の最善手を体験しましょう。':'勝敗は未確認です。'}`:'手番側が勝てる穴を選んでください。';
  const canManual=!motion&&!over&&!!acts&&!s.auto&&(pos.turn===0||!best);
  const choose=h=>{if(!current()||!canManual)return;s.paused=false;puzzleMove(s,h,pos.turn===0?'manual':'manual-other')};
  const board=motion?boardView(motion.before,{turn:motion.turn,bottom:0,relative:false,goals:motion.goals,playerLabels:p.labels}):boardView(pos.board,{turn:pos.turn,bottom:0,relative:false,goals:pos.goals,playerLabels:p.labels,marks:pos.mark,values:s.hints?hintWithRanks(acts,pos.hintRanks):null,onHole:canManual?choose:null});
  const eventText=motion?'石を配っています':over?winner===0?'あなたの勝ち':'相手の勝ち':!acts?'勝敗表を確認中…':pos.turn===1?(best?(s.paused?'相手の手番 · 一手ずつ確認':'相手の応手を確認しました'):'相手の手番 · 最善手は未確認'):'あなたの手番';
  const event=append(el('div','game-event '+(over&&!motion?'end':motion?'sowing':pos.turn===1?'thinking':'')),el('span',over&&!motion?'result-emblem':'event-dot'),el('span','event-text',eventText));event.setAttribute('role','status');
  const hand=el('span','hand-count',motion?'手元 0 石':'');const detail=el('span','motion-detail',motion?'石を配ります':pos.mark.length?'金色の輪：最後の石':'下段があなたの陣');
  const skip=btn('演出を飛ばす',()=>mountedMotion?.finish(),'skip-motion',!motion);skip.hidden=!motion;
  const stage=append(el('div','game-stage puzzle-stage '+(over&&!motion?'finished '+(winner===0?'victory':'defeat'):'')),append(el('div','meta match-meta'),el('strong','',p.study?p.id:`${puzzleLevels.find(([v])=>v===puzzle.level)[1]}　第${puzzle.index%ps.length+1}問 / ${ps.length}問${solvedPuzzles.has(puzzleKey(p))?' ✓':''}`),el('span','',`盤上 ${sum(motion?motion.before:pos.board)}石 / ${s.cursor}手`)),event,append(el('div','board-holder'),board),append(el('div','motion-strip'),hand,detail,skip));
  stage.dataset.problemId=p.id;
  const v=adultPuzzleValue(acts),evaluation=over?`実際の終局：${winner===0?'あなた':'相手'}の勝ち（ルールで確定）`:v===null?(acts?'現在の局面：勝敗は未確認。':'現在の局面：表を読み込み中…'):`現在の局面：${(pos.turn===0?v:1-v)===1?'あなたが勝てる':'相手が勝てる'}（最善手を続けた場合・表で確定）`;
  const prior=pos.entry;const last=prior?`${prior.turn===0?'あなた':'相手'}の${adultOfficialHoleNumber(prior.hole,prior.turn,0)}番 → ${{end:'終局',again:'もう一度自分の番になる手',pass:'手番交代'}[prior.kind]}。手を選んだ側から見て${valueText(prior.value)}${prior.value===null?'（勝敗表を参照できない場合を含みます）':'（表の値）'}。`:'';
  const pausedAuto=()=>{if(puzzle.session!==s||!s.auto)return;s.auto=false;s.paused=true;if(s.motion){autoButton.disabled=true;return}refresh()};
  const step=()=>{if(!current())return;s.auto=false;s.paused=true;if(s.cursor+1<s.states.length){puzzleJump(s,s.cursor+1);return}if(best)puzzleMove(s,best.hole,'step',true)};
  const canStep=!motion&&(s.cursor+1<s.states.length||(!over&&!!best&&(!root||s.hints||(p.study&&!p.quiz))));
  const autoButton=(host._session===s&&host.querySelector('.puzzle-auto'))||btn('',null,'primary puzzle-auto');
  autoButton.textContent=s.auto?'自動を止める':'最後まで自動で進める';autoButton.onclick=s.auto?pausedAuto:()=>{if(!current()||s.motion)return;s.auto=true;s.paused=false;refresh()};autoButton.disabled=!s.auto&&(!!motion||over||(root&&(!p.study||p.quiz))||!best);
  const navBefore=[btn('1手戻る',()=>puzzleJump(s,s.cursor-1),'',s.cursor===0),btn('1手進む',step,'',!canStep||s.auto)];
  const navAfter=[
   !s.auto&&s.paused&&!motion&&!over&&pos.turn===1&&best?btn('相手の応手を再開',()=>{s.paused=false;refresh()}):null].filter(Boolean);
  const navigation=autoButton.parentElement||append(el('div','controls puzzle-navigation'),autoButton);
  // Keep the auto control connected, including all its ancestors, throughout a session.
  for(const child of [...navigation.children])if(child!==autoButton)child.remove();
  autoButton.before(...navBefore);autoButton.after(...navAfter);
  const speed=select('演出の速さ',[['slow','ゆっくり'],['normal','標準'],['fast','速い'],['instant','演出なし']],visualSettings.speed,setAdultSpeed);
  const sound=btn(visualSettings.sound?'音：オン':'音：オフ',()=>toggleAdultSound(sound));sound.setAttribute('aria-pressed',String(visualSettings.sound));
  const reasons=acts?[...new Set(acts.filter(a=>a.value===null).map(a=>a.reason||'表は未確認'))]:[];
  const unknown=acts&&!best&&!over?el('p','note puzzle-unavailable','最善手を確定できないため、自動で先へ進めません。勝敗表を再取得するか、穴を自分で選んで進められます。未確認は負けではありません。'):null;
  const hintPanel=panel('各手の勝敗',s.hints?(acts?actionList(hintWithRanks(acts,pos.hintRanks),canManual?choose:null,true,{turn:pos.turn,bottom:0}):el('p','small',over?'終局です。':'表を読み込み中…')):el('p','small','ヒントを表示すると、現在の手番から見た各手の勝敗が分かります。'),...reasons.map(r=>el('p','note',r)),el('p','note','勝敗表は勝ち・負けの2値です。ここでの最善手は勝ちを保つ手です。最善手があればその手、全手が負けならそのうち1手を選びます。同じ評価の手のうち、最短で勝つ手や最も長く粘る手は保証しません。'));
  hintPanel.classList.add('puzzle-hints');
  if(s.hints&&!motion&&acts){const note=hintRankingNote(acts,pos.hintRanks);if(note)hintPanel.append(note);if(note&&pos.hintRanks===undefined)requestHintRanks(pos,pos.board,acts).then(r=>{if(!r||!current()||!s.hints||s.motion||!hintPanel.isConnected)return;hintPanel.querySelector('.actions')?.replaceWith(actionList(hintWithRanks(acts,r),canManual?choose:null,true,{turn:pos.turn,bottom:0}));note.replaceWith(hintRankingNote(acts,r));for(const pit of board.querySelectorAll('.pit.win'))if(r.some(x=>x.hole===+pit.dataset.hole&&x.rank===1)){pit.querySelector('.hole-eval').textContent='勝★';pit.dataset.evaluation='勝ち・おすすめ';pit.setAttribute('aria-label',`${pit.dataset.name}、石${pit.dataset.count}個、勝ち・おすすめ`)}})}
  const history=el('div','history puzzle-history');if(!s.cursor)history.textContent='まだ手を選んでいません。';else s.states.slice(1,s.cursor+1).forEach((x,i)=>history.append(el('span','',`${i+1}. ${x.entry.turn===0?'あなた':'相手'} ${adultOfficialHoleNumber(x.entry.hole,x.entry.turn,0)}番（${valueText(x.entry.value)}）`)));
  const beforeNav=[controls,stage,status(verdict,first?.value===0),el('p','puzzle-evaluation',motion?'配り終えてから現在の局面を確認します。':evaluation)];
  const afterNav=[append(el('div','controls puzzle-commands'),btn(s.hints?'ヒントを隠す':root?'答えを見る':'ヒントを表示',()=>{s.hints=!s.hints;refresh()},'',!!motion||over),acts?.some(a=>a.value===null)?btn('表を再取得',()=>{pos.acts=null;pos.request=null;pos.hintRanks=undefined;pos.hintRankPromise=null;coverage();refresh()},'',!!motion):null,btn('もう一度',()=>{puzzle.session=null;refresh()}),p.study?null:btn('前の問題',()=>previousPuzzle(ps)),p.study?null:btn('次の問題',()=>nextPuzzle(ps),'primary'),p.study?null:btn('問題一覧',()=>openPuzzleList(data.puzzles))),
   !motion&&last?el('p','note',last):null,unknown,
   append(append(el('details','puzzle-tools'),el('summary','','演出の設定')),append(el('div','controls experience-controls'),speed,sound))].filter(Boolean);
  const primary=navigation.parentElement||append(panel(null),navigation);primary.classList.add('puzzle-primary');
  const toolsOpen=primary.querySelector('.puzzle-tools')?.open;
  for(const child of [...primary.children])if(child!==navigation)child.remove();
  navigation.before(...beforeNav);navigation.after(...afterNav);if(toolsOpen)primary.querySelector('.puzzle-tools').open=true;
  for(const child of [...host.children])if(child!==primary)child.remove();
  if(!primary.isConnected)host.append(primary);host._session=s;
  host.append(hintPanel,panel('手の記録',history),panel('研究へ',btn('この局面を編集する',()=>{setResearchPosition(pos.board,[pos.goals[pos.turn],pos.goals[1-pos.turn]],'',pos.turn);location.hash='research'})));
  if(motion){const view=animateAdultMove(board,hand,detail,motion,()=>{if(s.motion!==motion)return;s.motion=null;refresh()});mountedMotion={finish:view.finish,cancel:()=>{view.cancel();if(s.motion===motion)s.motion=null}};return}
  if(over){s.auto=false;showVictory(stage,s);return}
  if(!acts){
   pos.request??=table.actions(pos.board).then(a=>{pos.acts=a;pos.request=null;return a},e=>{pos.acts=moves(pos.board).map(m=>({...m,value:null,reason:`勝敗表を読み込めません：${e.message}`}));pos.request=null;return pos.acts});
   pos.request.then(()=>{if(current())refresh()});return;
  }
  if(!best){if(s.auto){s.auto=false;s.paused=true;refresh()}return}
  if(s.auto||(!s.paused&&pos.turn===1))setTimeout(()=>{if(current()&&!s.motion&&(s.auto||(!s.paused&&pos.turn===1)))puzzleMove(s,best.hole,s.auto?'auto':'reply',true)},s.auto?120:180);
 }).catch(e=>{if(alive(token,'puzzles'))host.replaceChildren(panel(null,status(`問題を読めません：${e.message}`,true),btn('再取得',()=>{coverage();refresh()})))})
}
// Model pits and goal counts are mover-relative; turn identifies their fixed
// physical owner. The display always keeps player 0 at the bottom.
export function adultFreeAdvance(position,move){
 const goals=position.goals.map((n,i)=>n+move.goals[i]);
 return {board:move.board,goals:move.same?goals:goals.reverse(),turn:move.same?(position.turn??0):1-(position.turn??0)};
}
const research={position:{board:[...INITIAL],goals:[0,0],turn:0},history:[],note:''};
function setResearchPosition(board,goals=[0,0],note='',turn=0){
 research.position={board:board.slice(),goals:goals.slice(),turn};research.history=[];research.note=note;
}
function renderResearch(token){heading('05 / EXPLORE','自由研究');
 const position=research.position,{board:p,goals,turn}=position,fixedGoals=turn?[goals[1],goals[0]]:goals,orientation={turn,bottom:0,relative:false,goals:fixedGoals,playerLabels:['下段','上段']},inputs=[],positionValue=el('strong','research-position-value',terminal(p)===null?'勝敗表を確認中…':`手番側：${valueText(terminal(p))}（終局）`);positionValue.setAttribute('role','status');
 // The visual order mirrors boardView: top 6→1, bottom 1→6.
 // Store inputs by model index, not DOM order, so validate() always receives a then b.
 const inputRow=(side,indices,title)=>{const wrap=el('div','edit-row '+side);wrap.append(el('div','edit-row-title',title));const row=el('div','edit '+side);indices.forEach(i=>{const physical=turn?(i+6)%12:i,number=physical<6?physical+1:physical+2,input=el('input');input.type='number';input.min='0';input.max='48';input.step='1';input.value=p[i];input.dataset.boardIndex=i;input.dataset.boardNumber=String(number);input.setAttribute('aria-label',`${i<6?'手番側':'相手'}の穴${number}番`);inputs[i]=input;row.append(append(el('label','',`${number}番`),input))});wrap.append(row);return wrap};
 const experience=researchExperience();const edit=append(el('div','board-editor'),el('h3','','盤の並びに合わせて入力'),append(el('div','edit-grid'),append(el('div','edit-goal edit-goal-14'),el('strong','','14'),el('span','','ゴール')),inputRow('edit-top',turn?[5,4,3,2,1,0]:[11,10,9,8,7,6],turn?'手番側の陣（上段）':'相手の陣（上段）'),inputRow('edit-bottom',turn?[6,7,8,9,10,11]:[0,1,2,3,4,5],turn?'相手の陣（下段）':'手番側の陣（下段）'),append(el('div','edit-goal edit-goal-7'),el('strong','','7'),el('span','','ゴール'))));const current=()=>alive(token,'research')&&research.position===position;const move=h=>{if(!current()||terminal(p)!==null||!p[h])return;const m=sow(p,h);research.history.push(position);research.position=adultFreeAdvance(position,m);research.note={end:'自陣が空になったため終局しました。',again:'同じ手番が続きます。',pass:'手番が移りました。'}[moveKind(m)];positionValue.textContent='石を配っています…';researchSow(page,holder.querySelector('.board'),experience,p,fixedGoals,turn,m,refresh)};const holder=el('div');holder.append(boardView(p,{...orientation,onHole:terminal(p)===null?move:null}));const answers=append(el('div'),el('p','small','表を読み込み中…'));
 const update=()=>{try{const q=validate(inputs.map(x=>x.value.trim()===''?NaN:Number(x.value)));setResearchPosition(q,[0,0],'編集した局面です。',turn);refresh()}catch(e){error.textContent=adultDisplayMessage(e.message)}};const error=el('p','losstext');error.setAttribute('role','status');layout([panel(null,append(el('div','meta'),el('span','',`盤上 ${sum(p)}石`),positionValue),holder,experience.strip,research.note?el('p','note',research.note):null,append(el('div','controls'),btn('1手戻す',()=>{research.position=research.history.pop();research.note='';refresh()},'',!research.history.length),btn('初期盤面',()=>{setResearchPosition(INITIAL);refresh()}),btn('練習用の盤面',()=>{const selected=adultPracticeStart(research.lastPracticeStart);research.lastPracticeStart=selected.board;setResearchPosition(selected.board);refresh()})),experience.controls),panel('盤面の編集',edit,error,append(el('div','controls'),btn('この盤面を調べる',update,'primary'),btn('手番を交換',()=>{setResearchPosition(flip(p),[goals[1],goals[0]],'手番を交換しました。',1-turn);refresh()})))],[panel('各手の勝敗',answers,btn('再取得',()=>{coverage();refresh()})),panel('自由盤面について',el('p','','48個以下で並びを作れます。初期盤面から到達できない局面も入力できます。公開された勝敗表にない局面は、勝敗を断定せず「未収録」と表示します。自由研究の評価には勝敗表を使います。対局相手として勝敗表を使うのは達人だけです。'))]);
 const columns=page.querySelector('.columns');columns.classList.add('research-free-columns');const [left,right]=columns.children;const [boardPanel,editorPanel]=left.children,[actionPanel,explanationPanel]=right.children;boardPanel.classList.add('research-free-board');editorPanel.classList.add('research-free-editor');actionPanel.classList.add('research-free-actions');explanationPanel.classList.add('research-free-explanation');columns.replaceChildren(boardPanel,actionPanel,editorPanel,explanationPanel);
 Promise.all([table.lookup(p,{coverage:true}),table.actions(p)]).then(([v,acts])=>{if(!current())return;positionValue.textContent=`手番側：${terminal(p)!==null?valueText(terminal(p))+'（終局）':v.absent?'未収録':valueText(v.value)}`;positionValue.className='research-position-value '+valueClass(terminal(p)??v.value);answers.replaceChildren(el('p','research-action-summary',actionSummary(acts)),actionList(acts,move,true,{turn,bottom:0}),el('p','note',v.reason));holder.replaceChildren(boardView(p,{...orientation,onHole:terminal(p)===null?move:null,values:acts}));for(const reason of new Set(acts.map(a=>a.reason).filter(r=>r===ABSENT||r?.includes('表の置き場が混んでいます')||r?.includes('同梱表で確定'))))if(reason!==v.reason)answers.append(el('p','note',reason));if(acts.some(a=>a.value===null&&!a.absent))answers.append(el('p','note','通信または未取得の手は未確認です。'))})}
// Replay with the shared rule model. These functions have no tree-depth limit.
export function adultTreePosition(start,path){
 let p=validate(start.slice()),turn=0;const goals=[0,0];
 for(const h of path){if(terminal(p)!==null)throw Error('終局後の手');const m=sow(p,Number(h)-1);goals[turn]+=m.goals[0];goals[1-turn]+=m.goals[1];p=m.board;if(!m.same)turn=1-turn}
 return {board:p,turn,goals};
}
export function researchPosition(initial,path){return adultTreePosition(Array(12).fill(initial),path)}
// A view reads one entry per normalized board. Returning to an earlier board
// reuses it; a late response updates only its own entry, never the current path.
export function adultTreeAnalysis(reader){
 const cache=new Map();
 return {
  get(board,prepared=null){
   const legal=moves(board),t=terminal(board);
   if(t!==null)return {acts:[],value:t,pending:null,source:'terminal'};
   if(prepared?.length===legal.length&&legal.every(m=>prepared.some(a=>a.hole===m.hole&&(a.value===0||a.value===1)))){
    const acts=legal.map(m=>({...m,value:prepared.find(a=>a.hole===m.hole).value,reason:'事前に解析した勝敗表の値'}));return {acts,value:adultPuzzleValue(acts),pending:null,source:'prepared'};
   }
   const key=board.join(',');if(cache.has(key))return cache.get(key);
   const entry={acts:null,value:null,pending:null,source:'table'};cache.set(key,entry);
   entry.pending=Promise.resolve().then(()=>reader.actions(board.slice())).then(acts=>{entry.acts=acts},e=>{entry.acts=legal.map(m=>({...m,value:null,reason:`勝敗表を読み込めません：${e.message}`}))}).then(()=>{entry.value=adultPuzzleValue(entry.acts);entry.pending=null;return entry});return entry;
  },
  retry(board){cache.delete(board.join(','))}
 };
}
const treeAnalysis=adultTreeAnalysis(table);
export function adultOpeningChoices(acts,turn,mode){
 if(!acts)return [];
 if(mode==='all'||turn===1)return acts;
 const wins=acts.filter(a=>a.value===1);return wins.length?wins:acts;
}
function researchActions(p,winning){return moves(p).map(m=>({...m,value:winning.includes(m.hole+1)?1:0,reason:'全48石の解析結果（生成時の表）'}))}
const sourceLabels={reach_uniform:'到達可能な序盤局面を均等に抽出',walk_random:'ランダムに選ぶ模擬対局',walk_mixed:'安全を重視する模擬対局',endgame_all:'8石以下の全配置'};
const ruleLabels={rightmost:'右端',leftmost:'左端',extra_right:'連続優先',fewest_own:'自陣残石最少',most_goals:'両ゴール最多',avoid_reply_extra:'相手の連続穴を減らす',finish_extra_own:'勝利・もう一度自分の番・自陣最少',finish_safe_extra_own:'安全複合'};
const ruleNotes=['一番右の空でない穴を選ぶ。','一番左の空でない穴を選ぶ。','もう一度自分の番になる手を優先し、その中で右端を選ぶ。','配った後、自分の陣に残る石が最も少ない手を選ぶ。','今回、両方のゴールへ入る石の合計が最も多い手を選ぶ。','相手が選ぶと相手の番が続く穴の数を最も少なくする。自分の番が続く手と即勝ちは0として比べる。','今の手番で勝つ → もう一度自分の番になる手 → 自陣の石を減らす、の順で選ぶ。','今の手番で勝つ → 相手が次の手番で勝つ手を避ける → もう一度自分の番になる手 → 自陣の石を減らす → 相手の連続穴を減らす、の順で選ぶ。'];
const pct=v=>v==null?'—':`${(v*100).toFixed(1)}%`, num=v=>v==null?'—':fmt(v), ci=(lo,hi)=>lo==null||hi==null?'—':`${pct(lo)}–${pct(hi)}`;
const pathText=(p,initial=4)=>adultOfficialPathText(Array(12).fill(initial),p,0);
function resultTable(headers,rows,cls=''){
 const tab=el('table','result-table '+cls),tr=el('tr');headers.forEach(h=>{const t=el('th','',h);t.scope='col';tr.append(t)});tab.append(append(el('thead'),tr));
 const body=el('tbody');for(const row of rows){const r=el('tr');for(const [i,x] of row.entries()){const cell=el(i===0?'th':'td');if(i===0)cell.scope='row';else if(cls==='result-full-reach-table')cell.dataset.label=headers[i];if(x instanceof Node)cell.append(x);else cell.textContent=String(x);r.append(cell)}body.append(r)}tab.append(body);
 const holder=append(el('div','result-table-scroll'),tab);holder.tabIndex=0;holder.setAttribute('role','region');holder.setAttribute('aria-label',headers.join('、'));return holder;
}
function rateBar(v,kind=''){const bar=el('div','result-bar '+kind),fill=el('span');fill.style.width=v==null?'0%':`${v*100}%`;bar.setAttribute('aria-hidden','true');bar.append(fill);return bar}
const resultsState={path:'',mode:'strategy',nextMode:'strategy',n:48,rule:'finish_safe_extra_own',pattern:null,patternB:null,example:0,revealed:new Set(),pop:48};
function resultSection(id,k,title,...children){const s=panel(null,el('div','eyebrow',k),el('h2','',`${Number(k.slice(0,2))}. ${title}`),...children);s.id='result-'+id;s.classList.add('result-section');return s}
function openingResults(d){
 const state=resultsState,first=el('div','result-first-grid'),treeHost=el('div','result-opening-view');let drawId=0,localMotion=null;
 const root=d.tree[''],completed=d.first.filter(r=>r[1]),winning=completed.filter(r=>r[2]);
 const firstSection=resultSection('first','01 / FIRST TURN','初期盤面は'+(root[1]?'先手の勝ち':'後手の勝ち'),el('p','result-lead',`各穴${d.initial}石から、両者が最善手を続けた場合。最初の勝ち筋は ${root[2].split('').map(x=>`${x}番`).join('・')} から始まります。初回手番${completed.length}通りのうち、先手が勝てるのは ${winning.map(r=>pathText(r[0],d.initial)).join(' と ')} です。`),first,el('p','note','手順の番号は盤に表示される番号です。先手の手は1〜6番、後手の手は8〜13番で表します。選ぶと「序盤の勝ち筋」の盤に反映されます。'));
 const treeSection=resultSection('opening','02 / OPENING','序盤の勝ち筋をたどる',el('p','','先手のすべての最善手と、後手のすべての応手を辿れます。全合法手の探索では、負けの手も試せます。手番側とは、その局面で次に石を配る側で、先手とは限りません。'),treeHost);
 function draw(){
  localMotion?.cancel();localMotion=null;
  const serial=++drawId,path=state.path,node=d.tree[path],{board,turn,goals}=researchPosition(d.initial,path),over=terminal(board)!==null;
  const prepared=node?researchActions(board,[...node[2]].map(Number)):null,analysis=treeAnalysis.get(board,prepared),acts=analysis.acts;
  const value=terminal(board)??node?.[1]??analysis.value,allowed=over?[]:adultOpeningChoices(acts,turn,state.mode);
  const current=()=>treeHost.isConnected&&active==='results'&&serial===drawId&&state.path===path;
  const experience=researchExperience();
  const choose=h=>{if(!current()||!allowed.some(a=>a.hole===h))return;const m=sow(board,h);if(state.mode==='strategy'&&turn===0&&acts.find(a=>a.hole===h).value!==1){state.mode='all';state.nextMode='all'}state.path+=String(h+1);treeHost.querySelector('.status').textContent='石を配っています…';researchSow(treeHost,boardNode,experience,board,goals,turn,m,draw);localMotion=mountedMotion};
  first.replaceChildren(...completed.map(([p,,v])=>{const b=btn('',()=>{state.path=p;state.mode=v?'strategy':'all';state.nextMode=state.mode;draw();treeSection.scrollIntoView({block:'start'})},'result-first-choice '+(v?'is-win':'is-loss'));b.dataset.path=p;b.setAttribute('aria-pressed',String(path===p));append(b,el('strong','',pathText(p,d.initial)),el('span',v?'wintext':'losstext',v?'先手 勝ち':'先手 負け'));return b}));
  const actionButtons=el('div','result-branch-grid');for(const a of acts||[]){const number=adultOfficialHoleNumber(a.hole,turn,0),available=allowed.includes(a),b=btn('',()=>choose(a.hole),'result-branch '+(a.value===1?'is-win':a.value===0?'is-loss':'is-unknown'),!available);b.dataset.number=String(number);b.dataset.hole=String(a.hole);append(b,el('strong','',`${number}番　${a.absent?'未収録':valueText(a.value)}`),el('span','small',available?(state.mode==='strategy'&&turn===0&&a.value===1?'勝ち筋を維持する手':moveKind(a)==='again'?'もう一度自分の番になる手':'次の局面へ'):'全合法手の探索で試せます'));actionButtons.append(b)}
  const seat=turn+1,firstWin=value===null?null:turn===0?value:1-value;
  const summary=over?`終局：${firstWin===1?'先手':'後手'}の勝ち（ルールで確定）`:analysis.pending?`手番：${names[turn]} ／ 勝敗表を確認中…`:value===null?`手番：${names[turn]} ／ 勝敗は未確認です。`:`手番：${names[turn]} ／ 手番側は${valueText(value)} ／ 最善手なら${firstWin?'先手':'後手'}が勝つ`;
  const note=over?'自陣が空になったところで終局です。':analysis.pending?'この局面の各手を読み込んでいます。終わるまで少しお待ちください。':acts?.some(a=>a.value===null)?'読めない手の勝敗は未確認です。再取得するか、穴を自分で選んで先へ進めます。':state.mode==='strategy'?'先手はどの最善手でも選べます。後手はすべての応手を選べます。最短・最長の手順ではありません。':'穴を選んで次の局面へ進めます。勝敗は、そこから両者が最善手を続けた場合の値です。';
  const pathLabel=el('p','result-path',`${path.length>10?'… '+adultOfficialPathTail(Array(12).fill(d.initial),path,8):pathText(path,d.initial)}　${path.length}手　${sum(board)}石`);pathLabel.title=pathText(path,d.initial);
  const boardNode=boardView(board,{turn,bottom:0,goals,relative:false,values:acts,onHole:choose,allowedHoles:allowed.map(a=>a.hole)});
  treeHost.setAttribute('aria-busy',String(!!analysis.pending));treeHost.dataset.depth=String(path.length);treeHost.dataset.source=analysis.source;
  replace(treeHost,append(el('div','controls'),select(`次の探索範囲（今：${state.mode==='strategy'?'勝ち筋の例・全応手':'全合法手の探索'}）`,[['strategy','勝ち筋の例・全応手'],['all','全合法手の探索']],state.nextMode,v=>{state.nextMode=v}),btn('範囲を切り替える',()=>{if(state.mode!==state.nextMode&&state.nextMode==='strategy')state.path='';state.mode=state.nextMode;draw()}),btn('初期盤面',()=>{state.path='';draw()},'',!path),btn('1手戻る',()=>{state.path=path.slice(0,-1);draw()},'',!path)),pathLabel,status(summary),
   append(el('div','result-board-stage'),boardNode,experience.strip,experience.controls),el('p','note',note),actionButtons,
   acts?.some(a=>a.value===null)?btn('表を再取得',()=>{treeAnalysis.retry(board);draw()}):null,
   append(el('div','controls'),!over?btn('手番側で続きを体験',()=>startResearchStudy(board,acts.filter(a=>a.value===1).map(a=>a.hole+1),{seat,goals,title:pathText(path,d.initial),actions:acts}),'primary',!acts):null,!over&&seat===2?btn('先手側で続きを体験',()=>startResearchStudy(board,acts.filter(a=>a.value===1).map(a=>a.hole+1),{seat,goals,human:1,title:pathText(path,d.initial),actions:acts}),'',!acts):null,btn('自由盤面で調べる',()=>{setResearchPosition(board,[goals[turn],goals[1-turn]],'研究結果の局面です。',turn);location.hash='research'})),
   el('p','note',`最初の${d.depth}手はすぐ表示できます。その先も深さの上限なく、勝敗表を読みながら終局まで辿れます。勝敗表を参照できない場合は未確認と表示し、最善手とは断定しません。`));
  analysis.pending?.then(()=>{if(current())draw()});
 }
 draw();return [firstSection,treeSection];
}
function accuracyResults(d,publication){
 const state=resultsState,host=el('div','result-accuracy-view'),data=d.reach_choice;
 const unpack=row=>Object.fromEntries(data.columns.map((k,i)=>[k,row[i]]));
 const rows=data.rows.map(unpack),total=unpack(data.total),ratio=(a,b)=>b?a/b:null;
 const rate=v=>v==null?'—':`${(v*100).toFixed(2)}%`;
 const random=r=>ratio(r.random_choice_units60,60*r.choice_n);
 const rules=d.heuristic_rules,glossaryItems=append(el('ul','result-glossary-items'),...rules.map((id,i)=>append(el('li'),el('strong','',`${ruleLabels[id]}：`),el('span','',ruleNotes[i]))));
 const glossary=append(el('details','result-details result-glossary'),el('summary','','8つの目安の定義'),glossaryItems,el('p','note','同点なら右端を選びます（「左端」を除く）。最後の2つは、今の手番中に自陣を空にできるかを先に確かめます。'),el('p','note','ここでいう「もう一度自分の番になる手」は、最後の石がどちらかのゴールに入る手を数えています。その手で勝って終局し、実際にはもう一度選ばない場合も含みます。'));glossary.open=true;
 const sample=el('p','result-sample'),chart=el('div','result-rate-chart'),layerLabel=el('h3','','全層の正答率（2〜48石）');
 const summary=append(el('div','reach-choice-summary'),el('h3','','集計した局面'),el('p','',`初期盤面から到達可能な局面は ${num(publication.reachable_all.total.positions)}局面で、48石以下の全局面の約${(100*publication.reachable_all.total.positions/publication.reachable_all.total.arrangements).toFixed(2)}%です（終局を含む）。手番側は、その局面で次に石を配る側で、先手とは限りません。`),el('p','result-lead',`${fmt(total.choice_n)} 局面（${rate(ratio(total.choice_n,total.positions))}）`),el('p','note',`初期盤面から到達可能な非終局 ${fmt(total.positions)} 局面のうち、最善手と負け手が両方ある盤。全手が勝ちの ${fmt(total.all_win_n)} 局面と、全手が負けの ${fmt(total.all_lose_n)} 局面は正答率の集計から除外しました。`));
 let all=true;state.n=Math.max(0,Math.min(48,state.n));
 const minus=btn('−',()=>setLayer(state.n-1)),plus=btn('＋',()=>setLayer(state.n+1));minus.setAttribute('aria-label','石数を1つ減らす');plus.setAttribute('aria-label','石数を1つ増やす');
 const input=el('input');input.type='number';input.min='0';input.max='48';input.step='1';input.value=state.n;input.setAttribute('aria-label','盤上の石数');
 const allButton=btn('全層を表示',()=>{all=true;draw()},'result-all-layers');
 const picker=append(el('div','result-number-picker'),el('span','','盤上の石数（1層を選ぶ）'),minus,input,el('span','','石'),plus,allButton);
 function setLayer(n){if(!Number.isFinite(n))return;state.n=Math.max(0,Math.min(48,Math.round(n)));all=false;draw()}
 input.onchange=()=>setLayer(input.valueAsNumber);input.onkeydown=e=>{const delta={ArrowLeft:-1,ArrowDown:-1,ArrowRight:1,ArrowUp:1}[e.key];if(delta){e.preventDefault();setLayer(state.n+delta)}};
 function draw(){
  const r=all?total:rows[state.n];input.value=state.n;minus.disabled=state.n===0;plus.disabled=state.n===48;allButton.setAttribute('aria-pressed',String(all));
  host.dataset.layer=all?'all':String(r.n);layerLabel.textContent=all?'全層の正答率（2〜48石）':`${r.n}石の正答率`;
  sample.textContent=`選び分けが要る盤 ${fmt(r.choice_n)}件 ／ 非終局 ${fmt(r.positions)}件（${rate(ratio(r.choice_n,r.positions))}）${r.choice_n?'':'・対象なし'}`;
  chart.replaceChildren(...[...rules,'random'].map(id=>{
   const hits=id==='random'?null:r[id+'_choice_correct_n'],v=id==='random'?random(r):ratio(hits,r.choice_n),row=append(el('div','result-rate-row'),append(el('div','result-rate-label'),el('strong','',id==='random'?'ランダムに選ぶ（期待値）':ruleLabels[id]),el('strong','',rate(v))),rateBar(v,id==='random'?'baseline':''),el('div','small',id==='random'?'合法手を等確率で選ぶ場合':`${fmt(hits)} / ${fmt(r.choice_n)} 件で最善手`));row.dataset.rule=id;return row;
  }));
 }
 const trendHost=el('div','reach-choice-trend');
 function drawTrend(){const id=state.rule;trendHost.replaceChildren(resultTable(['石数','選び分けが要る盤','非終局に占める割合','目安の正答率','ランダム期待値'],rows.map(r=>[`${r.n}石`,fmt(r.choice_n),rate(ratio(r.choice_n,r.positions)),rate(ratio(r[id+'_choice_correct_n'],r.choice_n)),rate(random(r))]),'result-trend'));trendHost.dataset.rule=id}
 const more=append(el('details','result-details reach-choice-layers'),el('summary','','石数ごとの一覧を見る'),select('比較する目安',rules.map(id=>[id,ruleLabels[id]]),state.rule,v=>{state.rule=v;drawTrend()}),trendHost);
 drawTrend();append(host,layerLabel,picker,sample,chart,more);draw();
 const holeChart=append(el('div','result-rate-chart reach-choice-holes'),...Array.from({length:6},(_,j)=>{const i=j+1,w=total[`hole${i}_win_n`],l=total[`hole${i}_legal_n`],v=ratio(w,l);return append(el('div','result-rate-row'),append(el('div','result-rate-label'),el('strong','',`${i}番`),el('strong','',rate(v))),rateBar(v),el('div','small',`${fmt(w)} / ${fmt(l)} 件`))}));
 const holes=append(el('div','reach-choice-part'),el('h3','','穴の位置ごとの最善手である割合（全層）'),el('p','note','選び分けが要る盤のうち、その穴に石があり選べる場合だけが分母です。番号は手番側を手前にした1〜6番です。'),holeChart);
 const facts=[['ゴールで配り終える手がある盤',total.extra_any_n,total.choice_n],['ゴールで配り終える手がすべて負けの盤',total.extra_all_lose_n,total.extra_any_n],['8つの目安がすべて外す盤',total.no_rule_correct_n,total.choice_n],['8つの目安がすべて当たる盤',total.all_rules_correct_n,total.choice_n]];
 const caveats=append(el('div','reach-choice-part'),el('h3','','目安が通用しない場合もある（全層）'),el('p','note','2行目だけはゴールで配り終える手がある盤が分母です。他の行は選び分けが要る盤すべてが分母です。'),...facts.map(([name,h,n])=>append(el('div','result-rate-row reach-choice-fact'),append(el('div','result-rate-label'),el('strong','',name),el('strong','',rate(ratio(h,n)))),rateBar(ratio(h,n)),el('div','small',`${fmt(h)} / ${fmt(n)} 件`))));
 const hist=[];for(let l=2;l<=6;l++)for(let w=1;w<l;w++)hist.push([l,w,fmt(total[`l${l}_w${w}`]),rate(ratio(total[`l${l}_w${w}`],total.choice_n))]);
 const distribution=append(el('details','result-details reach-choice-distribution'),el('summary','','合法手と最善手の数の組み合わせ（全層）'),el('p','note','最善手が1つ以上、合法手より少ない組だけを表示します。割合の分母は選び分けが要る盤です。'),resultTable(['合法手','最善手','局面数','割合'],hist,'reach-choice-hist'));
 return resultSection('heuristics','03 / HEURISTICS','選び方の目安はどこまで当たるか',el('p','','初期盤面から到達可能で、最善手と負け手が混在する「選び分けが要る盤」の全数を集計しました。目安の正答率は、その盤で最善手（勝ちを保つ手）を選べた割合です。'),glossary,summary,host,holes,caveats,distribution,append(el('details','result-details'),el('summary','','割合と集計方法の補足'),el('p','','1手ごとの局面の種類数であり、対局での出やすさや人間の勝率ではありません。最善手しかない盤、負け手しかない盤、合法手が1つだけの盤は正答率の分母に含めません。'),el('p','','ランダムに選ぶ場合は、選べる穴を毎回同じ確率で選びます。各盤での最善手数÷合法手数の平均が期待値です。全層の割合は分子と分母をそれぞれ合計してから割ります。分母が0の時は対象なし（—）と表示します。'),el('p','','全数の集計であり、抽出による信頼区間はありません。各目安は常に通用する攻略法ではありません。')));
}
function mistakesResults(d){
 const state=resultsState,host=el('div','result-mistake-view');
 function draw(){const [source,n,p,bad,winning,trap]=d.examples[state.example];const [k,den,errors,rate,lo,hi]=trap,reveal=state.revealed.has(state.example);
  replace(host,append(el('div','controls'),select('例題',d.examples.map((x,i)=>[i,`例${i+1}・${x[1]}石・${sourceLabels[x[0]]}`]),state.example,v=>{state.example=+v;draw()})),el('p','','安全複合が選ぶ穴：'+bad+'番。本当に最善手でしょうか？'),append(el('div','result-board-stage'),boardView(p,{values:reveal?researchActions(p,winning):null})),append(el('div','controls'),btn(reveal?'答えを隠す':'答えを見る',()=>{if(reveal)state.revealed.delete(state.example);else state.revealed.add(state.example);draw()}),btn('最善手クイズとして試す',()=>startResearchStudy(p,winning,{seat:0,title:`誤答例${state.example+1}`,quiz:true}),'primary')),reveal?status(`${bad}番は負け。最善手は ${winning.map(x=>`${x}番`).join('・')}。`):null,
   el('p','note',`同じ集め方・${n}石・最善手${k}通りの盤で、安全複合が負け手を選んだ割合：${num(errors)} / ${num(den)}件（${pct(rate)}、95%区間 ${ci(lo,hi)}）。`));}
 draw();return resultSection('mistakes','04 / TRAPS','間違えやすい局面を試す',el('p','','「安全複合」でも負け手を選ぶ例です。目安だけで決めず、盤で続きを試してみましょう。選んで載せた例なので、間違いの起こりやすさ全体を表すものではありません。'),host,el('p','note','8石以下の例は、初期盤面から到達可能かどうかを問わず、すべての配置を対象に選んでいます。'));
}
function verificationResults(d){
 const link=el('a','','公開リポジトリ');link.href=GITHUB_URL||'https://github.com/imaeakira/mancala-basic-solved';link.rel='noopener noreferrer';
 return resultSection('verification','05 / SIMULATION','模擬対局の先後比較',el('p','','両者が同じ目安で手を選ぶ模擬対局で、先手が何回勝つかを比べました。'),resultTable(['選び方','対局数','先手の勝ち','先手勝率'],d.seats.map(x=>[sourceLabels[x[0]],num(x[1]),num(x[2]),pct(x[4])]),'result-seat-table'),el('p','note','「ランダムに選ぶ」は選べる穴を毎回同じ確率で選びます。「安全を重視」は80%で安全複合、20%でランダムに選びます。人間の実測勝率や、最善手を続けた時の勝率ではありません。'),append(el('details','result-details'),el('summary','','抽出による幅の目安を見る'),resultTable(['選び方','先手勝率の95%区間'],d.seats.map(x=>[sourceLabels[x[0]],ci(x[5],x[6])]))),append(el('p','note'),el('span','','解析と検証の詳しい資料は、'),link,el('span','','で公開しています。')));
}
function renderResults(token){
 heading('06 / RESULTS','研究結果');const host=el('div','stack results-host');page.append(host);host.append(panel(null,el('p','small','研究結果を読み込み中…')));
 Promise.all([content('research'),content('research-publication')]).then(([d,publication])=>{if(!alive(token,'results'))return;const sections=[...openingResults(d),accuracyResults(d,publication),mistakesResults(d),verificationResults(d)];const links=el('div','result-index');sections.forEach(s=>links.append(btn(s.querySelector('h2').textContent,()=>s.scrollIntoView({block:'start'}))));host.replaceChildren(links,...sections)}).catch(e=>{if(alive(token,'results'))host.replaceChildren(panel(null,status(`研究結果を読めません：${e.message}`,true),btn('再取得',()=>refresh())))})
}
function adultPublicLinks(){
 const hf=DATA_BASE.match(/^(https:\/\/huggingface\.co\/datasets\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+)\/resolve\/[0-9a-fA-F]{40}\/(?:[^?#]*)$/)?.[1];
 const links=[
  ['紹介記事（note）',ARTICLE_URL,'解析を始めたきっかけ、初期盤面は先手必勝という解析結果、練習用サイトを作った経緯を紹介しています。勝敗表からコツを引き出す研究についても読めます。'],
  ['研究資料（GitHub）',GITHUB_URL,'解析器・検査器・練習用サイトのコードと、勝ち筋や最善手を選ぶ目安の研究、検証の記録を公開しています。勝敗表を作り直すこともできます。'],
  ['勝敗表（Hugging Face）',hf,'初期盤面から現れ得るすべての局面を含む勝敗表です。双方が最善を尽くしたときに、手番の人が勝つか負けるかが分かります。']
 ].filter(([,url])=>typeof url==='string'&&/^https?:\/\/[^\s]+$/.test(url.trim()));
 if(!links.length)return null;
 const list=el('ul','public-link-list');
 for(const [label,url,description] of links){const a=el('a','',label);a.href=url.trim();a.target='_blank';a.rel='noopener noreferrer';list.append(append(el('li'),a,el('p','public-link-description',description)))}
 const section=panel('記事・公開資料へのリンク',list);section.classList.add('adult-public-links');return section;
}
function renderRecords(){
 heading('', '記録と資料');
 const transfer=el('div');transfer.id='adult-record-transfer';adultRecordPanel(transfer);
 const recordPanel=panel('記録を引き継ぐ',transfer);recordPanel.classList.add('adult-transfer');
 const about=panel('このサイトについて',el('p','','広告・アクセス解析・外部追跡はありません。'),el('p','','このサイトで遊ぶのは自由で、無料です。サイトのプログラム・絵・文章を、作者の許諾なく複製・改変・配布することはできません。'));about.classList.add('adult-site-about');
 layout([recordPanel],[adultPublicLinks(),about]);
}
if(page&&nav){
 document.addEventListener('pointerdown',()=>{if(['play','practice','puzzles','learn','research','results'].includes(active))armAdultAudio()},{capture:true,passive:true});
 document.addEventListener('keydown',()=>{if(['play','practice','puzzles','learn','research','results'].includes(active))armAdultAudio()},{capture:true});
 document.addEventListener('visibilitychange',()=>{if(document.hidden){mountedVictory?.cancel();mountedMotion?.finish()}});
 motionQuery?.addEventListener('change',()=>{if(motionQuery.matches){mountedVictory?.cancel();mountedMotion?.finish()}});
 restoreMatch(games.play);restoreGameSettings();openTab(location.hash.slice(1));coverage();
}
