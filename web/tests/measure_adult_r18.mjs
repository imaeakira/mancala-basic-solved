// Paired matches on fixed, reproducible reachable starts using the actual v2 table.
import {adultChooseOpponent,adultAdvancedSearch,adultRandomStart} from '../site/app.mjs';
import {Table} from '../site/data.mjs';
import {INITIAL,terminal,sum} from '../site/model.mjs';
import {readFile} from 'node:fs/promises';
import {performance} from 'node:perf_hooks';
const rngOf=seed=>()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
const files=new Map();
const reader=new Table('local',{prefetch:false,persistent:false,fetcher:async(url,{headers})=>{
 const path=url.split('/v2/')[1];let b=files.get(path);if(!b){try{b=await readFile(new URL('../site/data/v2/'+path,import.meta.url));files.set(path,b)}catch{return new Response('',{status:404})}}
 if(!headers.Range)return new Response(b);
 const [lo,hi]=headers.Range.match(/\d+/g).map(Number);return new Response(b.subarray(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${b.length}`}});
}});
const starts=Array.from({length:24},(_,i)=>adultRandomStart({min:12,max:20,rng:rngOf(i+100)}).board);
const ms=[],ds=[];for(const p of [INITIAL,...starts]){const t=performance.now(),r=adultAdvancedSearch(p);ms.push(performance.now()-t);ds.push(r.depth)}
console.log(JSON.stringify({search_ms:ms,depths:ds}));
for(const [l,r] of [[2,3],[3,4]]){
 let wins={[l]:0,[r]:0},plies=0,unknown=0;const games=[];
 for(const [index,start] of starts.entries())for(const levels of [[l,r],[r,l]]){
  let p=start,turn=0,n=0;while(terminal(p)===null){const result=await adultChooseOpponent(p,levels[turn],reader);if(levels[turn]===4&&!result.exact)unknown++;const m=result.move;p=m.board;if(!m.same)turn=1-turn;if(++n>500)throw Error('too long')}
  const winner=levels[terminal(p)===1?turn:1-turn];wins[winner]++;plies+=n;games.push({index,stones:sum(start),levels,winner,plies:n});
 }
 console.log(JSON.stringify({levels:[l,r],wins,plies,unknown,games}));
}
