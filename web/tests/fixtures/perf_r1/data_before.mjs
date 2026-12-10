import {locate,terminal,actionValue,moves,N6} from '../../../site/model.mjs';
export const CHUNK=524288, SPARSE_PAGE=4096;
export const ABSENT='初期局面から到達できない局面のため、表に載っていません';
const MAX_FULL=1024*1024, safe=x=>Number.isSafeInteger(x)&&x>=0;
const pad=n=>String(n).padStart(2,'0'), stem=b=>`n${pad(b.n)}/A${pad(b.A)}_B${pad(b.B)}`;
const view=b=>new DataView(b.buffer,b.byteOffset,b.byteLength);
function u64(v,i){const n=Number(v.getBigUint64(i,true));if(!safe(n))throw Error('64bit索引が範囲外');return n}
function upper(xs,i){let lo=0,hi=xs.length;while(lo<hi){const mid=(lo+hi)>>>1;if(xs[mid]<=i)lo=mid+1;else hi=mid}return lo-1}
async function boundedStream(reader,length){const out=new Uint8Array(length);let pos=0;try{while(true){const {done,value}=await reader.read();if(done)break;if(pos+value.length>length)throw Error('Range長または展開長が違います');out.set(value,pos);pos+=value.length}}finally{await reader.cancel().catch(()=>{})}if(pos!==length)throw Error('Range長または展開長が違います');return out}
async function boundedBytes(r,length){if(!r.body)throw Error('応答本文がありません');return boundedStream(r.body.getReader(),length)}
async function inflate(enc,length){return boundedStream(new Blob([enc]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader(),length)}
function retrySeconds(r){const rate=r.headers.get('RateLimit')||'',match=rate.match(/(?:^|;)\s*t\s*=\s*(\d+)/i);if(match)return Math.max(1,Number(match[1]));const retry=r.headers.get('Retry-After');if(retry&&/^\d+$/.test(retry))return Math.max(1,Number(retry));if(retry){const t=Date.parse(retry);if(Number.isFinite(t))return Math.max(1,Math.ceil((t-Date.now())/1000))}return 300}
export class Table {
  constructor(base,{fetcher=globalThis.fetch.bind(globalThis),cacheSize=128,timeout=8000,version=2,now=()=>Date.now(),fallbackBase=null,fallbackMax=20,onBusy=()=>{}}={}){
    this.base=base.replace(/\/$/,'')+`/v${version}/`;this.version=version;this.fetcher=fetcher;this.cacheSize=cacheSize;this.timeout=timeout;this.now=now;this.cache=new Map();this.inflight=new Map();this.urls=new Map();this.blockedUntil=0;this.manifestPromise=null;this.blocks=null;this.fallbackMax=fallbackMax;this.onBusy=onBusy;
    this.fallback=fallbackBase&&fallbackBase.replace(/\/$/,'')!==base.replace(/\/$/,'')?new Table(fallbackBase,{fetcher,cacheSize:32,timeout,version,now}):null;
  }
  busy(){const seconds=Math.ceil((this.blockedUntil-this.now())/1000);return seconds>0?`表の置き場が混んでいます（あと約${seconds}秒待って再取得）`:''}
  async request(path,headers,consume){
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),this.timeout),origin=this.base+path;
    try{
      let saved=this.urls.get(path);if(saved?.expires&&saved.expires<=this.now()){this.urls.delete(path);saved=null}
      for(let attempt=0;attempt<2;attempt++){
        const busy=this.busy();if(busy)throw Error(busy);
        const url=saved?.url||origin;let res;
        try{res=await this.fetcher(url,{headers,signal:controller.signal,redirect:'follow',credentials:'omit',referrerPolicy:'no-referrer'})}
        catch(e){if(saved&&attempt===0&&!controller.signal.aborted){if(this.urls.get(path)===saved)this.urls.delete(path);saved=null;continue}throw e}
        if(res.status===429){this.blockedUntil=Math.max(this.blockedUntil,this.now()+1000*retrySeconds(res));res.body?.cancel().catch(()=>{});this.onBusy(this.busy());throw Error(this.busy())}
        if(saved&&attempt===0&&(res.status===401||res.status===403||res.status===404||res.status===410)){
          res.body?.cancel().catch(()=>{});if(this.urls.get(path)===saved)this.urls.delete(path);saved=null;continue;
        }
        const result=await consume(res);
        if(this.blockedUntil&&this.now()>=this.blockedUntil){this.blockedUntil=0;this.onBusy('')}
        if(res.url&&res.url!==origin){const u=new URL(res.url),expires=Number(u.searchParams.get('Expires'))*1000;this.urls.set(path,{url:res.url,expires:expires||null})}
        return result;
      }
    }finally{clearTimeout(timer)}
  }
  async json(path){return this.request(path,{},async r=>{if(!r.ok)throw Error(`HTTP ${r.status}`);return r.json()})}
  manifest(){if(!this.manifestPromise)this.manifestPromise=this.json('manifest.json').then(m=>{
    if(m.version!==this.version||m.rules!=='mancala-basic-48'||m.chunk_positions!==CHUNK||m.compression!=='deflate-raw'||!Array.isArray(m.blocks)||(m.version===2&&(!safe(m.dense_max)||m.dense_max>48||m.sparse_page_positions!==SPARSE_PAGE)))throw Error('目録の形式が違います');
    const map=new Map();let prev=-1;
    for(const b of m.blocks){
      if(![b.n,b.A,b.B,b.positions,b.chunks,b.dat_bytes,b.wins].every(safe)||b.n>48||b.A+b.B!==b.n||b.positions!==N6[b.A]*N6[b.B]||b.wins>b.positions||b.n*49+b.A<=prev)throw Error('目録の区画が不正');
      if(m.version===1){if(b.chunks!==Math.ceil(b.positions/CHUNK)||b.dat_bytes<b.chunks)throw Error('目録の区画が不正')}
      else{const sparse=b.n>m.dense_max;if(b.kind!==(sparse?'sparse':'dense')||![b.count,b.published_wins].every(safe)||b.count>b.positions||b.published_wins>b.count||b.published_wins>b.wins||(!sparse&&(b.count!==b.positions||b.published_wins!==b.wins))||b.chunks!==Math.ceil(b.count/(sparse?SPARSE_PAGE:CHUNK))||b.dat_bytes<b.chunks||(!b.count&&b.dat_bytes!==0))throw Error('目録の収録数が不正')}
      prev=b.n*49+b.A;map.set(`${b.A},${b.B}`,b)
    }this.blocks=map;return m
  }).catch(e=>{this.manifestPromise=null;throw e});return this.manifestPromise}
  async range(path,start,end,total){if(!(safe(start)&&safe(end)&&safe(total)&&start<end&&end<=total))throw Error('不正な範囲');return this.request(path,{Range:`bytes=${start}-${end-1}`},async r=>{const reject=msg=>{r.body?.cancel().catch(()=>{});throw Error(msg)};if(r.status===206){const cr=r.headers.get('Content-Range');if(cr!==`bytes ${start}-${end-1}/${total}`)return reject('Content-Range不一致（CORS設定も確認）');return boundedBytes(r,end-start)}if(r.status===200&&total<=MAX_FULL&&Number(r.headers.get('Content-Length'))===total){const bytes=await boundedBytes(r,total);return bytes.slice(start,end)}return reject(`Range未対応 / HTTP ${r.status}`)})}
  async cached(key,fn){if(this.cache.has(key)){const x=this.cache.get(key);this.cache.delete(key);this.cache.set(key,x);return x}if(this.inflight.has(key))return this.inflight.get(key);const task=(async()=>{const out=await fn();this.cache.set(key,out);while(this.cache.size>this.cacheSize)this.cache.delete(this.cache.keys().next().value);return out})();this.inflight.set(key,task);try{return await task}finally{this.inflight.delete(key)}}
  async chunk(b,c){return this.cached(`d:${b.A},${b.B},${c}`,async()=>{const path=stem(b),idx=await this.range(path+'.idx',8*c,8*c+16,8*(b.chunks+1)),dv=view(idx),lo=u64(dv,0),hi=u64(dv,8);if(hi-lo>131072||(c===0&&lo!==0)||(c===b.chunks-1&&hi!==b.dat_bytes))throw Error('区画の索引が不正');const enc=await this.range(path+'.dat',lo,hi,b.dat_bytes),expected=Math.ceil(Math.min(CHUNK,b.positions-c*CHUNK)/8),out=await inflate(enc,expected);if(c===b.chunks-1&&b.positions%8&&out.at(-1)>>(b.positions%8))throw Error('余りビットが不正');return out})}
  async sparseIndex(b){return this.cached(`i:${b.A},${b.B}`,async()=>{const size=16*b.chunks+8,dv=view(await this.range(stem(b)+'.idx',0,size,size)),first=new Float64Array(b.chunks),off=new Float64Array(b.chunks+1);for(let c=0;c<b.chunks;c++){first[c]=u64(dv,16*c);off[c]=u64(dv,16*c+8);if(first[c]>=b.positions||(c&&(first[c]<=first[c-1]||off[c]<=off[c-1])))throw Error('疎索引が不正')}off[b.chunks]=u64(dv,16*b.chunks);if(off[0]!==0||off[b.chunks]!==b.dat_bytes||off[b.chunks]<=off[b.chunks-1])throw Error('疎索引の端が不正');return {first,off}})}
  async sparsePage(b,c,index){return this.cached(`s:${b.A},${b.B},${c}`,async()=>{const count=Math.min(SPARSE_PAGE,b.count-c*SPARSE_PAGE),length=8*count+Math.ceil(count/8),lo=index.off[c],hi=index.off[c+1];if(hi-lo>2*length+64)throw Error('疎塊が大きすぎます');const raw=await inflate(await this.range(stem(b)+'.dat',lo,hi,b.dat_bytes),length),dv=view(raw),ids=new Float64Array(count);for(let j=0;j<count;j++){ids[j]=u64(dv,8*j);if(ids[j]>=b.positions||(j&&ids[j]<=ids[j-1]))throw Error('疎塊の番号が不正')}const bits=raw.subarray(8*count);if(ids[0]!==index.first[c]||(c+1<b.chunks&&ids.at(-1)>=index.first[c+1])||(count%8&&bits.at(-1)>>(count%8)))throw Error('疎塊の境界が不正');return {ids,bits}})}
  async lookup(p,{coverage=false}={}){
    const t=terminal(p),{A,B,i}=locate(p);if(t!==null&&!coverage)return {value:t,reason:'ルールで確定'};
    // Complete bundled layers are authoritative; never consume remote quota for them.
    if(this.fallback&&A+B<=this.fallbackMax){
      const local=await this.fallback.lookup(p,{coverage});
      return local.value===null?local:{...local,reason:`${local.reason}／同梱表で確定`,fallback:true};
    }
    let result;
    try{await this.manifest();const b=this.blocks.get(`${A},${B}`);if(!b)result={value:t,reason:t!==null?'ルールで確定（表に未収録）':'表に未収録'};
      else if(b.kind==='sparse'){
        let value=null;if(b.count){const index=await this.sparseIndex(b),c=upper(index.first,i);if(c>=0){const {ids,bits}=await this.sparsePage(b,c,index),j=upper(ids,i);if(j>=0&&ids[j]===i)value=(bits[j>>>3]>>(j%8))&1}}
        result=value===null?{value:null,reason:ABSENT,absent:true}:{value,reason:'勝敗表'};
      }else{const c=Math.floor(i/CHUNK),j=i%CHUNK,bytes=await this.chunk(b,c);result={value:(bytes[Math.floor(j/8)]>>(j%8))&1,reason:'勝敗表'}}
    }catch(e){result={value:t,reason:`表を読めません：${e.message}${t!==null?'（ルールで確定）':''}`}}
    return result;
  }
  async actions(p){return Promise.all(moves(p).map(async m=>{const r=await this.lookup(m.board);return {...m,value:actionValue(r.value,m.same),reason:r.reason,absent:r.absent}}))}
}
