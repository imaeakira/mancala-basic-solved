// Real legal play against the current site policies, deterministic local table.
import {readFileSync,writeFileSync} from 'node:fs';
import {terminal} from '../../../site/model.mjs';
import {planMove,fixedRing} from '../../../site/kids-core.mjs';
import {kidChoose} from '../../../site/kids-coach.mjs';
import {Table} from '../../../site/data.mjs';
const base=new URL('../../../site/',import.meta.url),cache=new Map();
const fetcher=async(url,opt={})=>{const key=new URL(url,base).href;let b=cache.get(key);if(!b){b=readFileSync(new URL(key));cache.set(key,b)}const m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':b.length}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
const table=new Table('./data/',{fetcher}),rng=()=>0;
const result=[];for(const [n,level] of [[1,0],[4,3]]){let board=Array(12).fill(n),turn=0,goals=[0,0],winner=null,steps=[];while(terminal(board)===null){const planned=n===1&&turn===0&&steps.length<4?[0,1,3,2][steps.length]:null;const {move}=planned===null?await kidChoose(board,turn===0?4:[0,1,2,4][level],table,rng):{move:{hole:planned}};if(turn===0)steps.push({ring:fixedRing(board,turn,goals),hole:move.hole});const next=planMove(board,turn,goals,move.hole);({board,turn,goals,winner}=next)}if(winner!==0)throw Error(`expected win ${n}/${level}`);result.push({n,level,steps,final:fixedRing(board,turn,goals),winner})}
const text=JSON.stringify(result,null,2)+'\n';if(process.argv.includes('--check')){if(readFileSync(new URL('replays.json',import.meta.url),'utf8')!==text)throw Error('replay fixture mismatch')}else writeFileSync(new URL('replays.json',import.meta.url),text,'utf8');console.log(`verified ${result.length} full games, ${result.map(x=>x.steps.length).join('/')} human moves`);
