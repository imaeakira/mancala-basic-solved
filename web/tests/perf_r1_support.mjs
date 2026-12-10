// Deterministic transport fixture. Dense 0..20 uses the shipped, real tables.
// Dense 21..42 and sparse 43..48 have valid binary layouts but SYNTHETIC values.
// Never ship these generated values as game data: this is a reader/performance test.
import {readFile} from 'node:fs/promises';
import {deflateRawSync} from 'node:zlib';
import {INITIAL, N6, locate, moves, sum, terminal} from '../site/model.mjs';

export const FIXTURE_BASE='https://huggingface.co/datasets/test/perf-r1/resolve/'+'9'.repeat(40);
export const FIXTURE_LOCAL='https://perf-local.invalid/data/';
const LOCAL_ROOT=new URL('../site/data/v2/',import.meta.url);
const CHUNK=524288, PAGE=4096;
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const pad=n=>String(n).padStart(2,'0');
const prefix=(A,B)=>`n${pad(A+B)}/A${pad(A)}_B${pad(B)}`;
const bit=(raw,i)=>(raw[i>>>3]>>>(i&7))&1;
const ones=Uint8Array.from({length:256},(_,b)=>b.toString(2).replaceAll('0','').length);
const countBits=raw=>raw.reduce((n,b)=>n+ones[b],0);

export function gameBoards(games=2, maxPlies=48) {
  let seed=20261210;
  const random=()=>((seed=seed*16807%2147483647)/2147483647);
  const result=[];
  for(let g=0;g<games;g++){
    let p=INITIAL.slice();
    for(let ply=0;ply<maxPlies&&terminal(p)===null;ply++){
      result.push({game:g,ply,stones:sum(p),board:p});
      const candidates=moves(p);p=candidates[Math.floor(random()*candidates.length)].board;
    }
  }
  return result;
}

export async function makeFixture({games=2,maxPlies=48}={}) {
  const realManifest=JSON.parse(await readFile(new URL('manifest.json',LOCAL_ROOT),'utf8'));
  const files=new Map(),virtual=new Map(),raw=Buffer.alloc(CHUNK/8),blocks=realManifest.blocks.filter(b=>b.n<=20).map(b=>({...b}));
  let seed=343597383;
  for(let i=0;i<raw.length;i++){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;raw[i]=seed&255;}
  const enc=deflateRawSync(raw),fullWins=countBits(raw),tails=new Map();
  const tail=positions=>{
    if(!tails.has(positions)){
      const bytes=Buffer.from(raw.subarray(0,Math.ceil(positions/8)));
      if(positions%8)bytes[bytes.length-1]&=(1<<(positions%8))-1;
      tails.set(positions,{enc:deflateRawSync(bytes),wins:countBits(bytes)});
    }
    return tails.get(positions);
  };
  for(let n=21;n<=42;n++)for(let A=0;A<=n;A++){
    const B=n-A,positions=N6[A]*N6[B],chunks=Math.ceil(positions/CHUNK),last=positions-(chunks-1)*CHUNK,t=tail(last),length=(chunks-1)*enc.length+t.enc.length;
    const b={n,A,B,positions,chunks,dat_bytes:length,wins:(chunks-1)*fullWins+t.wins,kind:'dense',count:positions,published_wins:(chunks-1)*fullWins+t.wins};
    blocks.push(b);
    const path=prefix(A,B);virtual.set(path+'.idx',{length:8*(chunks+1),slice(lo,hi){const first=Math.floor(lo/8),last=Math.ceil(hi/8),out=Buffer.alloc((last-first)*8);for(let c=first;c<last;c++)out.writeBigUInt64LE(BigInt(c===chunks?length:c*enc.length),8*(c-first));return out.subarray(lo-first*8,hi-first*8);}});
    virtual.set(path+'.dat',{length,slice(lo,hi){const out=Buffer.alloc(hi-lo);let p=lo;while(p<hi){const c=Math.min(Math.floor(p/enc.length),chunks-1),src=c===chunks-1?t.enc:enc,offset=p-c*enc.length,count=Math.min(src.length-offset,hi-p);src.copy(out,p-lo,offset,offset+count);p+=count;}return out;}});
  }
  const boards=gameBoards(games,maxPlies),sparseIds=new Map(),seen=new Set();
  function add(p,depth){
    if(sum(p)<=42)return;
    const {A,B,i}=locate(p),k=`${A},${B}`;
    if(!sparseIds.has(k))sparseIds.set(k,new Set());sparseIds.get(k).add(i);
    const visit=p.join(',')+':'+depth;if(depth<=0||seen.has(visit))return;seen.add(visit);
    for(const m of moves(p))add(m.board,depth-1);
  }
  for(const row of boards)add(row.board,3);
  for(let n=43;n<=48;n++)for(let A=0;A<=n;A++){
    const B=n-A,positions=N6[A]*N6[B],ids=[...(sparseIds.get(`${A},${B}`)||[])].sort((a,b)=>a-b),chunks=Math.ceil(ids.length/PAGE),parts=[],index=Buffer.alloc(16*chunks+8);let offset=0,wins=0;
    for(let c=0;c<chunks;c++){
      const page=ids.slice(c*PAGE,(c+1)*PAGE),bytes=Buffer.alloc(page.length*8+Math.ceil(page.length/8));
      page.forEach((i,j)=>{bytes.writeBigUInt64LE(BigInt(i),j*8);const v=bit(raw,i%CHUNK);wins+=v;bytes[page.length*8+(j>>>3)]|=v<<(j&7);});
      index.writeBigUInt64LE(BigInt(page[0]),16*c);index.writeBigUInt64LE(BigInt(offset),16*c+8);const chunk=deflateRawSync(bytes);parts.push(chunk);offset+=chunk.length;
    }
    index.writeBigUInt64LE(BigInt(offset),16*chunks);
    const b={n,A,B,positions,chunks,dat_bytes:offset,wins,kind:'sparse',count:ids.length,published_wins:wins};blocks.push(b);
    if(chunks){files.set(prefix(A,B)+'.idx',index);files.set(prefix(A,B)+'.dat',Buffer.concat(parts));}
  }
  const manifest={...realManifest,dense_max:42,blocks};
  files.set('manifest.json',Buffer.from(JSON.stringify(manifest)));
  async function get(path){
    if(virtual.has(path))return virtual.get(path);
    if(!files.has(path))files.set(path,await readFile(new URL(path,LOCAL_ROOT)));
    const bytes=files.get(path);return {length:bytes.length,slice:(lo,hi)=>bytes.subarray(lo,hi)};
  }
  return {manifest,boards,get,syntheticValue(p){const {i,A,B}=locate(p);return A+B>20?bit(raw,i%CHUNK):null;}};
}

export function delayedHF(fixture,{hopMs=0,bandwidthBytesPerSecond=Infinity}={}) {
  const stats={calls:0,hops:0,bytes:0,requests:[],active:0,maxActive:0,local_calls:0},cdn='https://perf-cdn.invalid';
  const fetcher=async(url,options={})=>{
    const u=String(url),path=u.replace(/^.*\/(?:v2|data)\//,'').split('?')[0],remote=u.startsWith(FIXTURE_BASE),direct=u.startsWith(cdn),local=u.startsWith(FIXTURE_LOCAL),hops=local?0:direct?1:3;
    if(!remote&&!direct&&!local)throw Error('Unexpected fixture URL: '+u);
    const range=new Headers(options.headers).get('Range');
    if(local)stats.local_calls++;else stats.calls++;stats.hops+=hops;stats.active++;stats.maxActive=Math.max(stats.maxActive,stats.active);
    try{
      if(hopMs)await pause(hopMs*hops);
      if(options.signal?.aborted)throw new DOMException('Aborted','AbortError');
      let f;try{if(local){const data=await readFile(new URL(path,LOCAL_ROOT));f={length:data.length,slice:(lo,hi)=>data.subarray(lo,hi)};}else f=await fixture.get(path);}catch{return new Response('',{status:404});}
      const match=range&&/^bytes=(\d+)-(\d+)$/.exec(range),lo=match?+match[1]:0,hi=match?+match[2]+1:f.length;
      if(lo<0||hi>f.length||hi<=lo)return new Response('',{status:416});
      const body=f.slice(lo,hi);if(!local)stats.bytes+=body.length;
      stats.requests.push({path,range,hops,bytes:body.length});
      if(!local&&Number.isFinite(bandwidthBytesPerSecond)&&hopMs)await pause(body.length*1000/bandwidthBytesPerSecond);
      const headers={'Content-Length':String(body.length),'Access-Control-Allow-Origin':'*','Access-Control-Expose-Headers':'Content-Range,RateLimit,Content-Length'};
      if(match)headers['Content-Range']=`bytes ${lo}-${hi-1}/${f.length}`;
      const result=new Response(body,{status:match?206:200,headers});
      Object.defineProperty(result,'url',{value:local?u:cdn+'/v2/'+path+'?Expires=4102444800'});
      return result;
    }finally{stats.active--;}
  };
  return {fetcher,stats,reset(){stats.calls=0;stats.hops=0;stats.bytes=0;stats.requests=[];stats.maxActive=stats.active;}};
}

export const timing=async fn=>{const t=performance.now(),value=await fn();return {ms:performance.now()-t,value};};
export const summary=xs=>{const sorted=xs.slice().sort((a,b)=>a-b);return {n:xs.length,median_ms:Math.round(sorted.length%2?sorted[(sorted.length-1)/2]:(sorted[sorted.length/2-1]+sorted[sorted.length/2])/2),p90_ms:Math.round(sorted[Math.max(0,Math.ceil(sorted.length*.9)-1)]),max_ms:Math.round(sorted.at(-1))};};
