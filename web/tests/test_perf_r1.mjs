import assert from 'node:assert/strict';
import {test} from 'node:test';
import {Table as Before} from './fixtures/perf_r1/data_before.mjs';
import {Table as After} from '../site/data.mjs';
import {chooseMove as chooseBefore} from './fixtures/perf_r1/ai_before.mjs';
import {chooseMove as chooseAfter} from '../site/ai.mjs';
import {moves,terminal,sum} from '../site/model.mjs';
import {makeFixture,delayedHF,FIXTURE_BASE} from './perf_r1_support.mjs';

const signature=actions=>actions.map(x=>({hole:x.hole,board:x.board,same:x.same,value:x.value,absent:!!x.absent}));
const fixturePromise=makeFixture({games:2,maxPlies:64});

test('reader values: real bundled dense + synthetic 21..42 dense and 43..48 sparse match frozen reader',async()=>{
  const fixture=await fixturePromise,oldNet=delayedHF(fixture),newNet=delayedHF(fixture);
  const before=new Before(FIXTURE_BASE,{...oldNet,cacheSize:512});
  const after=new After(FIXTURE_BASE,{...newNet,cacheSize:512,prefetch:false,persistent:false,optimize:true});
  let positions=0,actions=0;
  for(const row of fixture.boards){
    const p=row.board,[a,b]=await Promise.all([before.lookup(p),after.lookup(p)]);
    assert.equal(b.value,a.value,`lookup ${p}`);assert.equal(!!b.absent,!!a.absent);
    if(sum(p)>20&&terminal(p)===null)assert.equal(b.value,fixture.syntheticValue(p));
    const [aa,bb]=await Promise.all([before.actions(p),after.actions(p)]);
    assert.deepEqual(signature(bb),signature(aa),`actions ${p}`);
    assert.ok(bb.every(x=>x.value===0||x.value===1));positions++;actions+=bb.length;
  }
  console.log(`PERF_R1 values: ${positions} positions / ${actions} legal actions; synthetic high layers explicitly labelled`);
});

test('AI policy preserved for every level: identical chosen hole and exactness',async()=>{
  const fixture=await fixturePromise,before=new Before(FIXTURE_BASE,delayedHF(fixture)),after=new After(FIXTURE_BASE,{...delayedHF(fixture),prefetch:false,persistent:false});
  const rows=fixture.boards.filter((_,i)=>i%9===0);
  for(const row of rows)for(const level of [0,1,2,3,4]){
    const [oldMove,newMove]=await Promise.all([chooseBefore(row.board,level,before,()=>.375),chooseAfter(row.board,level,after,()=>.375)]);
    assert.equal(newMove.move?.hole,oldMove.move?.hole,`${row.stones} stones / level ${level}`);
    assert.equal(newMove.exact,oldMove.exact);
    assert.equal(newMove.note,oldMove.note);
  }
});

test('one result is not reused for another board or another immutable dataset commit',async()=>{
  const fixture=await fixturePromise,network=delayedHF(fixture),table=new After(FIXTURE_BASE,{...network,prefetch:false,persistent:false});
  const row=fixture.boards.find(x=>x.stones>20&&x.stones<43),p=row.board,q=moves(p)[0].board;
  const a=await table.lookup(p),b=await table.lookup(q);
  assert.equal(a.value,fixture.syntheticValue(p));assert.equal(b.value,fixture.syntheticValue(q));
  // A separate namespace must request its own manifest. The fixture maps bytes
  // deliberately, while counting that it did not share the first instance.
  let requests=0;const other=new After(FIXTURE_BASE.replace(/9{40}$/,'8'.repeat(40)),{fetcher:(url,opts)=>{requests++;return network.fetcher(url.replace(/8{40}/,'9'.repeat(40)),opts);},prefetch:false,persistent:false});
  await other.lookup(p);assert.ok(requests>=1);
});
