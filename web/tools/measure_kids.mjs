// Seeded reproducible simulation. No remote table needed by default.
// Run: node tools/measure_kids.mjs [games per pair, even] [table directory]
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {Table} from '../site/data.mjs';
import {terminal} from '../site/model.mjs';
import {kidChoose} from '../site/kids-coach.mjs';
const games=Number(process.argv[2]||100);if(!Number.isInteger(games)||games<2||games%2)throw Error('positive even count required');
const tableRoot=pathToFileURL(resolve(process.argv[3]||fileURLToPath(new URL('../site/data/',import.meta.url)))+'/');
const localFetch=async(url,opt={})=>{const b=await readFile(new URL(url,tableRoot));const m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':b.length}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
const table=new Table('./',{fetcher:localFetch});let seed=0x4a6f7921;const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32};
const levels=[0,1,2,4],rows=[];let exact=0,approx=0;
async function game(n,l0,l1){let p=Array(12).fill(n),turn=0,steps=0;while(terminal(p)===null){const level=[l0,l1][turn],a=await kidChoose(p,level,table,rng);if(level===4){if(a.exact)exact++;else approx++}if(!a.move)throw Error('missing move');p=a.move.board;if(!a.move.same)turn=1-turn;if(++steps>5000)throw Error('termination');}return terminal(p)===1?turn:1-turn;}
for(let n=1;n<=4;n++)for(let i=0;i<levels.length;i++)for(let j=i+1;j<levels.length;j++){let wins=0,firstWins=0,secondWins=0;const e=exact,a=approx;for(let k=0;k<games;k++){const first=k%2===0;const w=await game(n,first?levels[i]:levels[j],first?levels[j]:levels[i]);if(w===(first?0:1)){wins++;if(first)firstWins++;else secondWins++}}const row={stones:n*12,player:levels[i],opponent:levels[j],games,wins,firstWins,secondWins,teacherExactMoves:exact-e,teacherFallbackMoves:approx-a};rows.push(row);console.error(JSON.stringify(row));}
console.log(JSON.stringify({seed:'0x4a6f7921',gamesPerPair:games,table:process.argv[3]?'provided':'bundled <=10 stones',rows},null,2));
