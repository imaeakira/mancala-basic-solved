// Run in either version with its own site modules. Positions and transport
// come from the existing deterministic test helper. Only bundled bits are used.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Table} from '../site/data.mjs';
import {rankWinningHints} from '../site/ai.mjs';
import {gameBoards, delayedHF, FIXTURE_LOCAL, FIXTURE_BASE, makeFixture} from './perf_r1_support.mjs';

function localReader(){
 const {fetcher,stats}=delayedHF(null);
 const table=new Table('./data',{prefetch:false,persistent:false,
   fetcher:(url,options)=>fetcher(FIXTURE_LOCAL+url.slice('./data/'.length),options)});
 return {table,stats};
}

const sample={games:24,maxPlies:512,distinctPositions:0,multi:0,ranked:0,skipped:0,autoCalls:0,manualExtra:0};
const seen=new Set();
let current,lastGame;
for(const {game,board,stones} of gameBoards(sample.games,sample.maxPlies)){
 if(stones>20||seen.has(board.join(',')))continue;
 seen.add(board.join(','));
 if(game!==lastGame){lastGame=game;current=localReader()}
 const {table,stats}=current;
 const acts=await table.actions(board);
 if(acts.filter(m=>m.value===1).length<2)continue;
 sample.multi++;
 const start=stats.local_calls;
 const ranks=await rankWinningHints(board,acts,table,{automatic:true});
 const ready=stats.local_calls;
 const manual=await rankWinningHints(board,acts,table);
 assert.deepEqual(manual,ranks,board.join(','));
 sample.autoCalls+=ready-start;
 sample.manualExtra+=stats.local_calls-ready;
 if(ranks)sample.ranked++;else sample.skipped++;
}
sample.distinctPositions=seen.size;

// Start a comparison while regular preparation is still in progress.
const {board}=JSON.parse(await readFile(new URL('./fixtures/win_hint_r1n.json',import.meta.url),'utf8')).fixtures.mixed;
const fixture=await makeFixture({games:0}),prefetch=[];
for(const site of ['kids','adult']){
 const {fetcher,stats}=delayedHF(fixture,{hopMs:2});
 const table=new Table(FIXTURE_BASE,{prefetch:false,persistent:false,fetcher,prefetchActions:site==='adult'});
 table.autoPrefetch=true;
 const actions=await table.actions(board);
 const primary=stats.calls;
 if(site==='kids')table.schedulePrepare(board,{delay:0});
 const best=r=>r?.filter(x=>x.rank===1).map(x=>x.hole+1)??[];
 const ranks=await rankWinningHints(board,actions,table,{automatic:true});
 await table.idle();
 const ready=stats.calls;
 const manual=await rankWinningHints(board,actions,table);
 prefetch.push({site,board,wins:actions.filter(x=>x.value===1).map(x=>x.hole+1),
   auto:best(ranks),manual:best(manual),primary,afterPrimary:ready-primary,additionalManual:stats.calls-ready});
}
console.log(JSON.stringify({sample,prefetch},null,2));
