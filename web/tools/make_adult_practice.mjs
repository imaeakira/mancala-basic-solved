// Generate a small, reproducible pool using the actual bundled v2 win/loss table.
// Paths are one-based, mover-relative; each starts at INITIAL. No network.
import {readFile,writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
import {Table} from '../site/data.mjs';
import {INITIAL,moves,terminal,sum,replay,actionValue} from '../site/model.mjs';
const source=new URL('../site/app.mjs',import.meta.url);
const tableDir=new URL('../site/data/v2/',import.meta.url);
export function localPracticeReader(){
 const files=new Map();return new Table('local',{prefetch:false,persistent:false,fetcher:async(url,{headers})=>{
  const path=url.split('/v2/')[1];let b=files.get(path);if(!b){try{b=await readFile(new URL(path,tableDir));files.set(path,b)}catch{return new Response('',{status:404})}}
  if(!headers.Range)return new Response(b);
  const [lo,hi]=headers.Range.match(/\d+/g).map(Number);return new Response(b.subarray(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${b.length}`}});
 }});
}
export async function verifyPractice(row,reader){
 const {board,path,wins}=row;const r=replay(INITIAL,0,[...path].map(h=>Number(h)-1));
 if(r.board.join(',')!==board.join(',')||terminal(board)!==null||sum(board)<12||sum(board)>20)throw Error('practice path or range');
 const parent=await reader.lookup(board,{coverage:true,tableEvidence:true});
 const actions=await Promise.all(moves(board).map(async m=>{const v=await reader.lookup(m.board,{coverage:true,tableEvidence:true});if(!v.tableVerified)throw Error('missing table evidence');return [m.hole+1,actionValue(v.value,m.same)]}));
 const actual=actions.filter(a=>a[1]===1).map(a=>a[0]);
 if(!parent.tableVerified||parent.value!==1||!actual.length||actual.length===actions.length||actual.join(',')!==wins.join(','))throw Error('practice table mismatch');
 return actual;
}
export async function buildPractice(){
 let seed=20261220;const rng=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32),reader=localPracticeReader(),pool=[],seen=new Set();
 for(let attempt=0;pool.length<96&&attempt<2000;attempt++){
  let board=[...INITIAL],path='';const candidates=[];
  while(terminal(board)===null&&sum(board)>=12){
   if(sum(board)<=20&&!seen.has(board.join(','))&&moves(board).length>1)candidates.push({board,path});
   const ms=moves(board),m=ms[Math.floor(rng()*ms.length)];board=m.board;path+=String(m.hole+1);
  }
  if(!candidates.length)continue;
  const row=candidates[Math.floor(rng()*candidates.length)];const actions=await reader.actions(row.board);
  if(actions.some(a=>a.value===null))throw Error('table unavailable');row.wins=actions.filter(a=>a.value===1).map(a=>a.hole+1);
  if(!row.wins.length||row.wins.length===actions.length)continue;
  await verifyPractice(row,reader);seen.add(row.board.join(','));pool.push(row);
 }
 if(pool.length!==96)throw Error('not enough positions');return pool;
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const pool=await buildPractice(),text=await readFile(source,'utf8'),block=`// BEGIN GENERATED PRACTICE POSITIONS\nexport const ADULT_PRACTICE_POSITIONS=Object.freeze(${JSON.stringify(pool)});\n// END GENERATED PRACTICE POSITIONS`,out=text.replace(/\/\/ BEGIN GENERATED PRACTICE POSITIONS[\s\S]*?\/\/ END GENERATED PRACTICE POSITIONS/,block);
 if(!text.includes('// BEGIN GENERATED PRACTICE POSITIONS'))throw Error('missing generated block');
 if(process.argv.includes('--check')){if(out!==text)throw Error('practice pool differs');}else await writeFile(source,out,'utf8');
 console.log(`PASS ${pool.length} reachable mixed-outcome positions (actual bundled table)`);
}
