// Seeded proxy matches; actual kidChoose policies and the bundled <=10 table.
import {readFile} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';
import {terminal} from '../site/model.mjs';
import {chooseMove,shallow} from '../site/ai.mjs';
import {kidChoose} from '../site/kids-coach.mjs';
import {kidMotionStep} from '../site/kids-core.mjs';
import {Table} from '../site/data.mjs';
const games=Number(process.argv[2]||100);if(!Number.isInteger(games)||games<2||games%2)throw Error('even games >=2');
let seed=0x7152026;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
const base=new URL('../site/',import.meta.url),fileCache=new Map();
const fetcher=async(url,opt={})=>{const key=new URL(url,base).href;let b=fileCache.get(key);if(!b){b=await readFile(new URL(key));fileCache.set(key,b)}const m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':b.length}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
const table=new Table('./data/',{fetcher}),rows=[],exactCache=new Map();
// Teacher policy is deterministic given a local table, so memoization does not change its play.
async function measuredOpponent(p,level){if(level!==4)return kidChoose(p,level,table,rng);const key=p.join(',');let a=exactCache.get(key);if(!a){a=await kidChoose(p,4,table,rng);exactCache.set(key,a)}return a}
const settings=[];for(let n=1;n<=4;n++)for(const learner of ['bonus','search3'])for(const level of [0,1,2,4])settings.push({n,learner,level});for(let n=1;n<=4;n++)for(const level of [0,1,2,4])settings.push({n,learner:'teacher',level});
for(const {n,learner,level} of settings){
 let wins=0,first=0,second=0,turns=0,secs=0,approx=0,aiTurns=0;const start=performance.now();
 for(let k=0;k<games;k++){let p=Array(12).fill(n),turn=0;const side=k%2;while(terminal(p)===null){let m;if(turn===side){m=learner==='bonus'?(await chooseMove(p,1,table,rng)).move:learner==='search3'?shallow(p,3):(await measuredOpponent(p,4)).move}else{const a=await measuredOpponent(p,level);m=a.move;aiTurns++;if(!a.exact)approx++}const stones=p[m.hole];secs+=(turn===side?2:.3)+kidMotionStep(stones,'normal')*stones/1000;turns++;p=m.board;if(!m.same)turn=1-turn}if((terminal(p)===1?turn:1-turn)===side){wins++;if(side===0)first++;else second++}}
 const row={n,learner,level,games,wins,first,second,meanMoves:turns/games,meanSeconds:secs/games,aiTurns,approx,computeSeconds:(performance.now()-start)/1000};rows.push(row);console.error(JSON.stringify(row));
}
console.log(JSON.stringify({seed:'0x7152026',timing:'normal animation + 2s learner/0.3s AI per move, excludes network',rows},null,2));
