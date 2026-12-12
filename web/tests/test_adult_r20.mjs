import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {ADULT_PRACTICE_POSITIONS,adultPracticeStart,adultDisplayMessage} from '../site/app.mjs';
import {localPracticeReader,verifyPractice,buildPractice} from '../tools/make_adult_practice.mjs';
const rngOf=seed=>()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
const text=async p=>readFile(new URL(p,import.meta.url),'utf8');
test('all 96 practice starts are witnessed by legal paths and every outcome is verified using the real bundled table',async()=>{
 const reader=localPracticeReader(),keys=new Set();
 for(const r of ADULT_PRACTICE_POSITIONS){assert.ok(!keys.has(r.board.join(',')));keys.add(r.board.join(','));await verifyPractice(r,reader)}
 assert.equal(keys.size,96);assert.deepEqual(await buildPractice(),ADULT_PRACTICE_POSITIONS);
 for(const seed of [12345,67890]){const rng=rngOf(seed),seen=new Set();let prev=null;for(let i=0;i<20;i++){const r=adultPracticeStart(prev,rng);assert.notDeepEqual(r.board,prev);seen.add(r.board.join(','));prev=r.board}assert.ok(seen.size>=10)}
 // Even a constant RNG cannot return the same board twice consecutively.
 const p=adultPracticeStart(null,()=>0);assert.notDeepEqual(adultPracticeStart(p.board,()=>0).board,p.board);
});
test('adult source has no obsolete user-facing words, except the input patterns used to normalize shared messages',async()=>{
 const source=await text('../site/app.mjs'),html=await text('../site/adult.html');
 const display=source.replace(/^export function adultDisplayMessage.*$/m,'').replaceAll('この盤面を調べる','').replaceAll('自由盤面で調べる','');
 assert.doesNotMatch(display+html,/勝ち手|分析|計算|調査|指す|指せ|指し|指さ|着手|調べ/);
 assert.equal(adultDisplayMessage('初級：即勝・連続着手を優先'),'初級：即勝・もう一度自分の番になる手を優先');
 assert.equal(adultDisplayMessage('中級：4着手読み（推定）'),'中級：4手読み（推定）');
 assert.equal(adultDisplayMessage('全着手が負けと確定'),'全手が負けと確定');
 assert.match(html,/<title>マンカラ研究室<\/title>/);assert.match(html,/MANCALA LAB \/ BASIC/);
 const labels=[...html.matchAll(/<button data-tab="[a-z]+">([^<]+)<\/button>/g)].map(m=>m[1]);
 assert.deepEqual(labels,['対局','ルール確認','勝ち筋練習','最善手クイズ','自由研究','研究結果']);
 const kids=await text('../site/kids.mjs'),parent=kids.slice(kids.indexOf('function parent(){'),kids.indexOf('recordTransferPanel(),',kids.indexOf('function parent(){')));
 assert.ok(parent.includes(labels.join('、')+'を利用できます。'));
 assert.ok(!parent.includes('棋譜の入出力'));
 assert.doesNotMatch(parent,/勝ち手|指す|指せ|指し|指さ|着手/);
 const detail=parent.match(/\[secretName\(\),'([^']+)'\]/)[1];assert.ok(detail.length<=150,detail.length);
});
