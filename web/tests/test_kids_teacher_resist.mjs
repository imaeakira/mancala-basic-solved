// 12/9：1こずつの対局で、せんせい が まめ より弱く見えた問題への直しの試験。
// 負けと決まった盤の せんせい（段4）は、ヒントの むらさき と同じ数え方の ねばる手
// （すぐ あいての ばんに なる 手の 中で、あいての かてる 手が いちばん 少ない 手）を選ぶ。
// 数えられない時（あいての 手の 値が 読めない・すぐ あいての ばんに なる 手が 無い）は、前と同じ いちばん左の手。
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {Table} from '../site/data.mjs';
import {moves,terminal} from '../site/model.mjs';
import {kidChoose,kidActions,positionOutcome,hintAdvice} from '../site/kids-coach.mjs';

const base=new URL('../site/',import.meta.url);
const fetcher=async(url,opt={})=>{
 const b=await readFile(new URL(url,base)),m=opt.headers?.Range?.match(/bytes=(\d+)-(\d+)/);
 if(!m)return new Response(b,{headers:{'Content-Length':String(b.length)}});
 const a=+m[1],z=+m[2];
 return new Response(b.subarray(a,z+1),{status:206,headers:{'Content-Range':`bytes ${a}-${z}/${b.length}`}});
};
const table=new Table('./data/',{fetcher});

test('負けと決まった盤の せんせい は、ヒントの むらさき と同じ ねばる手を選ぶ（1こずつ・子どもが先手で ほぼ正しく指す）',async()=>{
 let lost=0,differs=0,ties=0;
 for(let seed=1;seed<=30;seed++){
  let s=seed,p=Array(12).fill(1),teacher=false,plies=0;
  const rnd=()=>(s=(s*1103515245+12345)%2147483648)/2147483648;
  while(terminal(p)===null&&plies<200){
   const ms=moves(p);let m;
   if(teacher){
    const a=await kidActions(p,table),r=await kidChoose(p,4,table,()=>0);
    assert.equal(r.exact,true);
    if(positionOutcome(p,a)===0){
     const advice=await hintAdvice(a,table);
     if(advice.kind==='resist'){
      const pool=ms.filter(x=>advice.holes.includes(x.hole));
      assert.equal(r.move.hole,pool[0].hole);lost++;
      if(!advice.holes.includes(ms[0].hole))differs++;
      if(pool.length>1){ties++;assert.equal((await kidChoose(p,4,table,()=>0.999)).move.hole,pool.at(-1).hole)}
     }else assert.equal(r.move.hole,ms[0].hole);
    }
    m=r.move;
   }else{
    const a=await table.actions(p),w=a.filter(x=>x.value===1);
    m=w.length&&rnd()<0.9?w[Math.floor(rnd()*w.length)]:ms[Math.floor(rnd()*ms.length)];
   }
   p=m.board;if(!m.same)teacher=!teacher;plies++;
  }
 }
 console.log('負けの盤の せんせい の手:',lost,'いちばん左と違う手:',differs,'同じ数の手が2つ以上:',ties);
 assert.ok(lost>=20&&differs>=5,JSON.stringify({lost,differs}));
});

test('あいての 手の 値が 読めない時は、前と同じ いちばん左の手（推定の手にしない）',async()=>{
 const start=Array(12).fill(1),win=(await table.actions(start)).find(x=>x.value===1&&!x.same);
 assert.ok(win);const p=win.board,a=await kidActions(p,table);
 assert.equal(positionOutcome(p,a),0);
 const blind={actions:async b=>b.join()===p.join()?table.actions(b):moves(b).map(m=>({...m,value:null})),lookup:table.lookup.bind(table)};
 const r=await kidChoose(p,4,blind,()=>0);
 assert.equal(r.exact,true);assert.equal(r.move.hole,moves(p)[0].hole);
});
