import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {Table} from '../site/data.mjs';
import {FALLBACK_MAX} from '../site/config.mjs';
import {moves,terminal,moveKind,actionValue,sum} from '../site/model.mjs';
import {openingSide,teacherWarning,ruleHint,finishInTurn,kidChoose,OPENING_FACTS} from '../site/kids-coach.mjs';
import {chooseMove} from '../site/ai.mjs';
const base=new URL('../site/',import.meta.url),remote='https://test.invalid/resolve/commit/',calls=[];
const fetcher=async(url,opt={})=>{calls.push(url);if(url.startsWith(remote))return new Response('',{status:429,headers:{RateLimit:'r=0;t=12'}});const b=await readFile(new URL(url,base)),m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);if(!m)return new Response(b,{headers:{'Content-Length':b.length}});const a=+m[1],z=+m[2];return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}})};
const read=async path=>JSON.parse(await readFile(new URL(path,base),'utf8'));
test('R17 20-stone local-first: actual values, no HF even after 429; larger positions remote only',async()=>{
 const table=new Table(remote,{fetcher,fallbackBase:'./data/',fallbackMax:FALLBACK_MAX});calls.length=0;assert.equal(FALLBACK_MAX,20);
 const first=Array(12).fill(1);assert.equal((await table.lookup(first)).value,1);assert.deepEqual((await table.actions(first)).filter(m=>m.value===1).map(m=>m.hole),[0,4]);
 const q=(await read('content/kids-puzzles.json')).puzzles.find(q=>sum(q.board)===20)||{board:[2,2,2,2,1,1,2,2,2,2,1,1]};assert.equal(sum(q.board),20);assert.ok([0,1].includes((await table.lookup(q.board)).value));assert.equal(calls.filter(x=>x.startsWith(remote)).length,0);
 assert.equal((await table.lookup(Array(12).fill(2))).value,null);assert.match(table.busy(),/混ん/);const before=calls.filter(x=>x.startsWith(remote)).length;
 assert.ok((await table.actions(first)).every(x=>x.value===0||x.value===1));assert.equal(calls.filter(x=>x.startsWith(remote)).length,before);
 const broken=new Table(remote,{fallbackBase:'./data/',fetcher:async url=>{assert.ok(!url.startsWith(remote));throw Error('broken bundled file')}});assert.equal((await broken.lookup(first)).value,null);
});
test('R17 teacher never chooses a losing action from a solved winning position',async()=>{
 const table=new Table(remote,{fetcher,fallbackBase:'./data/',fallbackMax:20});calls.length=0;
 const puzzles=(await read('content/kids-puzzles.json')).puzzles;
 for(const q of puzzles){const a=await table.actions(q.board);for(const r of [await kidChoose(q.board,4,table),await chooseMove(q.board,3,table)]){assert.ok(r.exact);assert.equal(a.find(m=>m.hole===r.move.hole).value,1)}}
 let count=0;for(const learnerFirst of [true,false]){let p=Array(12).fill(1),turn=0;while(terminal(p)===null){const a=await table.actions(p);const teacherTurn=turn===Number(learnerFirst);const m=teacherTurn?(await kidChoose(p,4,table)).move:moves(p)[0];if(teacherTurn&&a.some(x=>x.value===1))assert.equal(a.find(x=>x.hole===m.hole).value,1);if(teacherTurn)assert.ok(a.every(x=>x.value!==null));p=m.board;if(!m.same)turn=1-turn;count++}if(!learnerFirst)assert.equal(terminal(p)===1?turn:1-turn,0)}
 assert.equal(calls.filter(x=>x.startsWith(remote)).length,0);console.log('R17 teacher actual moves:',count,'and 120 winning puzzles x2 policies');
});
test('R17 all four opening warnings, random choice, verified contradictions',async()=>{
 assert.deepEqual(OPENING_FACTS,{1:1,2:1,3:0,4:1});
 for(const n of [1,2,3,4]){const v=OPENING_FACTS[n];const proof=await openingSide(n,{lookup:async()=>({value:v})});const good=v?'first':'second',bad=v?'second':'first';assert.equal(teacherWarning(proof,good),'');assert.match(teacherWarning(proof,bad),/この ならびでは、せんせいは まけない/);assert.match(teacherWarning(proof,'random'),new RegExp(v?'あいてから':'じぶんから'));assert.equal(teacherWarning(await openingSide(n,{lookup:async()=>({value:1-v})}),bad),'');assert.equal(teacherWarning(await openingSide(n,{lookup:async()=>({value:null})}),bad),teacherWarning(proof,bad))}
});
test('R17 rule-only hints cannot be solved marks, and all advice follows rules',async()=>{
 const qs=(await read('content/kids-puzzles.json')).puzzles;let checked=0;
 for(const p of [...qs.map(q=>q.board),Array(12).fill(4),Array(12).fill(3)]){const a=ruleHint(p);assert.equal(a.kind,'rule');for(const h of a.holes){const m=moves(p).find(x=>x.hole===h);assert.ok(m);if(a.text.includes('さけよう')&&!a.text.includes('もういっかい'))assert.ok(!m.same&&finishInTurn(m.board));else if(a.text.includes('もういっかい'))assert.equal(moveKind(m),'again');else assert.ok(moveKind(m)==='end'||m.same&&finishInTurn(m.board));checked++}}
 assert.ok(checked>0);
});
