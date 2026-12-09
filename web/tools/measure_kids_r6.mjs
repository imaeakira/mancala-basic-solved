// Seeded, balanced first/second. No network or table claims.
import {moves,moveKind,terminal,actionValue} from '../site/model.mjs';
import {gentleMove} from '../site/kids-coach.mjs';
const games=Number(process.argv[2]||1000);
if(!Number.isInteger(games)||games<=0||games%2)throw Error('positive even games');
let seed=0x6a6f7921;
const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
const pick=ms=>ms[Math.floor(rng()*ms.length)];
function policy(p,kind){const ms=moves(p);if(kind==='random')return pick(ms);const ends=ms.filter(m=>actionValue(terminal(m.board),m.same)===1),bonus=ms.filter(m=>moveKind(m)==='again');return pick(ends.length?ends:bonus.length?bonus:ms)}
const rows=[];
for(let n=1;n<=4;n++)for(const learner of ['random','bonus'])for(const opponent of ['old','new']){
 let first=0,second=0;
 for(let k=0;k<games;k++){let p=Array(12).fill(n),turn=0;const side=k%2;
  while(terminal(p)===null){const m=turn===side?policy(p,learner):opponent==='old'?policy(p,'random'):gentleMove(p,rng);p=m.board;if(!m.same)turn=1-turn;}
  const winner=terminal(p)===1?turn:1-turn;if(winner===side){if(side===0)first++;else second++;}
 }
 rows.push({stones:12*n,learner,opponent,games,first,second,wins:first+second});
}
console.log(JSON.stringify({seed:'0x6a6f7921',rows},null,2));
