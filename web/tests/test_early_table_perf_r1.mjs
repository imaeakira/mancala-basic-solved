// Actual published sparse bytes: all pages and every value, no synthetic bits.
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {inflateRawSync} from 'node:zlib';
import {Table as Before} from './fixtures/perf_r1/data_before.mjs';
import {Table as After} from '../site/data.mjs';
import {INITIAL,N6,choose} from '../site/model.mjs';

const ROOT=new URL('../site/early/v2/',import.meta.url);
const BASE='https://huggingface.co/datasets/imaeakira/mancala-basic-solved/resolve/5723b7b3607be81d3e86b05ab5107b27afd23059';
const files=new Map();
const read=async path=>{if(!files.has(path))files.set(path,await readFile(new URL(path,ROOT)));return files.get(path)};
const transport=async(url,options={})=>{
  const path=String(url).split('/v2/')[1],bytes=await read(path),range=new Headers(options.headers).get('Range');
  if(!range)return new Response(bytes,{status:200,headers:{'Content-Length':String(bytes.length)}});
  const match=/^bytes=(\d+)-(\d+)$/.exec(range);assert.ok(match);
  const lo=+match[1],hi=+match[2];assert.ok(lo>=0&&hi>=lo&&hi<bytes.length);
  return new Response(bytes.subarray(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${bytes.length}`,'Content-Length':String(hi-lo+1)}});
};
function unrank(n,rank){
  const p=[];
  for(let k=5;k>0;k--){let value=0;while(rank>=choose(n-value+k-1,k-1)){rank-=choose(n-value+k-1,k-1);value++}p.push(value);n-=value}
  return [...p,n];
}
const boardAt=(b,i)=>[...unrank(b.A,Math.floor(i/N6[b.B])),...unrank(b.B,i%N6[b.B])];

test('actual early table: old/new agree on all 181 pages and all 561615 published values',async()=>{
  const before=new Before(BASE,{fetcher:transport,cacheSize:512});
  const after=new After(BASE,{fetcher:transport,cacheSize:512,prefetch:false,persistent:false});
  const [oldManifest,newManifest]=await Promise.all([before.manifest(),after.manifest()]);
  assert.deepEqual(newManifest,oldManifest);
  const result={source_commit:'5723b7b3607be81d3e86b05ab5107b27afd23059',layers:[45,46,47,48],blocks:0,empty_blocks:0,pages:0,positions:0,wins:0,lookup_samples:0,source_reach_sha256_checks:0};
  for(const block of oldManifest.blocks){
    assert.ok(block.n>=45&&block.n<=48);assert.equal(block.kind,'sparse');
    if(!block.count){result.empty_blocks++;continue}
    const [oldIndex,newIndex]=await Promise.all([before.sparseIndex(block),after.sparseIndex(block)]);
    assert.deepEqual(newIndex,oldIndex);
    const path=`n${String(block.n).padStart(2,'0')}/A${String(block.A).padStart(2,'0')}_B${String(block.B).padStart(2,'0')}`;
    const dat=await read(path+'.dat'),reach=createHash('sha256');let wins=0,positions=0;
    for(let c=0;c<block.chunks;c++){
      const [oldPage,newPage]=await Promise.all([before.sparsePage(block,c,oldIndex),after.sparsePage(block,c,newIndex)]);
      assert.deepEqual(newPage.ids,oldPage.ids);assert.deepEqual(newPage.bits,oldPage.bits);
      const raw=inflateRawSync(dat.subarray(oldIndex.off[c],oldIndex.off[c+1]));
      const count=oldPage.ids.length;assert.equal(raw.length,8*count+Math.ceil(count/8));reach.update(raw.subarray(0,8*count));
      for(let j=0;j<count;j++){
        assert.equal(newPage.ids[j],Number(raw.readBigUInt64LE(8*j)));
        const expected=(raw[8*count+(j>>>3)]>>>(j%8))&1;
        assert.equal((oldPage.bits[j>>>3]>>>(j%8))&1,expected);
        assert.equal((newPage.bits[j>>>3]>>>(j%8))&1,expected);wins+=expected;
      }
      for(const j of new Set([0,Math.floor(count/2),count-1])){
        const board=boardAt(block,oldPage.ids[j]);
        const [oldLookup,newLookup]=await Promise.all([before.lookup(board),after.lookup(board)]);
        assert.deepEqual(newLookup,oldLookup);assert.equal(newLookup.value,(newPage.bits[j>>>3]>>>(j%8))&1);result.lookup_samples++;
      }
      result.pages++;positions+=count;
    }
    assert.equal(positions,block.count);assert.equal(wins,block.published_wins);
    assert.equal(reach.digest('hex'),block.reach_sha256);
    result.blocks++;result.positions+=positions;result.wins+=wins;result.source_reach_sha256_checks++;
  }
  assert.equal(result.blocks,64);assert.equal(result.empty_blocks,126);assert.equal(result.pages,181);assert.equal(result.positions,561615);assert.equal(result.wins,282238);assert.equal(result.lookup_samples,543);
  assert.deepEqual(await after.actions(INITIAL),await before.actions(INITIAL));
  result.initial_value=(await after.lookup(INITIAL)).value;assert.equal(result.initial_value,1);
  const out=new URL('../evidence/perf_r1/',import.meta.url);await mkdir(out,{recursive:true});
  await writeFile(new URL('actual_early_value_equivalence.json',out),JSON.stringify(result,null,2)+'\n','utf8');
  console.log('ACTUAL EARLY EQUALITY '+JSON.stringify(result));
});
