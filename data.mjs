import {locate,terminal,actionValue,moves,N6,INITIAL} from './model.mjs';
import {DATA_BASE,DATA_FOLDER,FALLBACK_SPARSE_MIN,INDEX_BASE,INDEX_SOURCE,EARLY_BASE,EARLY_MIN} from './config.mjs';
export const CHUNK=524288, SPARSE_PAGE=4096;
export const ABSENT='初期局面から到達できない局面のため、表に載っていません';
const MAX_FULL=1024*1024, safe=x=>Number.isSafeInteger(x)&&x>=0;
const pad=n=>String(n).padStart(2,'0'), stem=b=>`n${pad(b.n)}/A${pad(b.A)}_B${pad(b.B)}`;
const view=b=>new DataView(b.buffer,b.byteOffset,b.byteLength);
function u64(v,i){const n=Number(v.getBigUint64(i,true));if(!safe(n))throw Error('64bit索引が範囲外');return n}
function upper(xs,i){let lo=0,hi=xs.length;while(lo<hi){const mid=(lo+hi)>>>1;if(xs[mid]<=i)lo=mid+1;else hi=mid}return lo-1}
async function boundedStream(reader,length){const out=new Uint8Array(length);let pos=0;try{while(true){const {done,value}=await reader.read();if(done)break;if(pos+value.length>length)throw Error('Range長または展開長が違います');out.set(value,pos);pos+=value.length}}finally{await reader.cancel().catch(()=>{})}if(pos!==length)throw Error('Range長または展開長が違います');return out}
async function boundedBytes(r,length){if(!r.body)throw Error('応答本文がありません');return boundedStream(r.body.getReader(),length)}
async function boundedJSON(r,limit=524288){
  if(!r.body)throw Error('応答本文がありません');
  const reader=r.body.getReader(),parts=[];let length=0;
  try{while(true){const {done,value}=await reader.read();if(done)break;length+=value.length;if(length>limit)throw Error('目録が大きすぎます');parts.push(value)}}finally{await reader.cancel().catch(()=>{})}
  const bytes=new Uint8Array(length);let offset=0;for(const part of parts){bytes.set(part,offset);offset+=part.length}
  return JSON.parse(new TextDecoder().decode(bytes));
}
async function inflate(enc,length){return boundedStream(new Blob([enc]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader(),length)}
function retrySeconds(r){const rate=r.headers.get('RateLimit')||'',match=rate.match(/(?:^|;)\s*t\s*=\s*(\d+)/i);if(match)return Math.max(1,Number(match[1]));const retry=r.headers.get('Retry-After');if(retry&&/^\d+$/.test(retry))return Math.max(1,Number(retry));if(retry){const t=Date.parse(retry);if(Number.isFinite(t))return Math.max(1,Math.ceil((t-Date.now())/1000))}return 300}
export class Table {
  constructor(base,{fetcher=globalThis.fetch.bind(globalThis),cacheSize=128,timeout=8000,version=2,now=()=>Date.now(),fallbackBase=null,fallbackMax=20,fallbackSparseMin=null,onBusy=()=>{},folder=null,optimize=true,prefetch=null,prefetchActions=true,persistent=true,persistenceOptions=undefined,prefetchRequests=12,prefetchBytes=1048576,prefetchPerMinute=64,prefetchBytesPerMinute=8388608,indexBase=null,indexSource=null,earlyBase=null,earlyMin=null}={}){
    const clean=base.replace(/\/$/,''),configured=clean===DATA_BASE.replace(/\/$/,'')&&version===2;
    const directory=folder??(configured?DATA_FOLDER:`v${version}`);
    if(!/^[A-Za-z0-9_-]+$/.test(directory))throw Error('表のフォルダー名が不正');
    this.base=clean+`/${directory}/`;this.version=version;this.fetcher=fetcher;this.cacheSize=cacheSize;this.timeout=timeout;this.now=now;this.cache=new Map();this.inflight=new Map();this.urls=new Map();this.blockedUntil=0;this.manifestPromise=null;this.blocks=null;this.fallbackMax=fallbackMax;this.onBusy=onBusy;
    this.fallbackSparseMin=fallbackSparseMin??(configured?FALLBACK_SPARSE_MIN:49);
    this.optimize=optimize;this.prefetchActions=prefetchActions;this.autoPrefetch=prefetch??(configured&&/^https:\/\/huggingface\.co\//.test(clean));
    this.prefetchLimits={requests:prefetchRequests,bytes:prefetchBytes,perMinute:prefetchPerMinute,bytesPerMinute:prefetchBytesPerMinute};
    this.prefetchWindow={since:now(),requests:0,bytes:0};this.prefetchGeneration=0;this.prefetchTimer=null;this.prefetchTask=Promise.resolve();this.preparedKey='';
    this.activeRequests=0;this.activeForeground=0;this.activeBackground=0;this.requestQueue=[];this.rangeQueue=[];this.rangeTimer=null;this.store=null;this.localIndexFailures=new Set();
    this.indexBase=indexBase??(configured?INDEX_BASE:'');this.indexSource=indexSource??(configured?INDEX_SOURCE:'');
    if(this.indexSource!==this.base)this.indexBase='';
    this.stats={requests:0,bytes:0,prefetchRequests:0,prefetchBytes:0,persistentHits:0,mergedRanges:0,indexHits:0};
    // Optional enhancement only. A denied sandbox or classic-script bridge
    // may reject the import / IndexedDB; ordinary Range loading still works.
    this.persistenceReady=persistent?import('./table-cache.mjs').then(m=>{
      const namespace=m.pinnedTableNamespace(this.base,this.version);
      if(namespace)this.store=m.createPersistentByteCache(namespace,persistenceOptions);
      return this.store;
    }).catch(()=>null):Promise.resolve(null);
    this.fallback=fallbackBase&&fallbackBase.replace(/\/$/,'')!==clean?new Table(fallbackBase,{fetcher,cacheSize:32,timeout,version,now,folder:`v${version}`,optimize,prefetch:false,persistent:false}):null;
    const early=earlyBase??(configured?EARLY_BASE:'');this.earlyMin=earlyMin??(configured?EARLY_MIN:45);
    this.early=early&&early.replace(/\/$/,'')!==clean?new Table(early,{fetcher,cacheSize:64,timeout,version,now,folder:`v${version}`,optimize,prefetch:false,persistent:false}):null;
    // Never hold initial rendering for the table. Only the configured remote
    // instance warms the standard start, after the page has time to paint.
    if(this.autoPrefetch)this.schedulePrepare(INITIAL);
  }
  async storage(){
    if(this.store)return this.store;
    // The optional module can itself load slowly. Waiting here is bounded and
    // async; neither module evaluation nor the first usable screen waits.
    let timer;
    try{return await Promise.race([this.persistenceReady,new Promise(resolve=>{timer=setTimeout(()=>resolve(null),30)})])}
    finally{clearTimeout(timer)}
  }
  prefetchAllowed(){try{return !(globalThis.document?.hidden||globalThis.navigator?.connection?.saveData)}catch{return false}}
  stopError(){const error=Error('先読みの上限または更新');error.code='PREFETCH_STOP';return error}
  reserve(work,bytes){
    if(!work||work.promoted)return;
    if(work.generation!==this.prefetchGeneration||!this.prefetchAllowed())throw this.stopError();
    const now=this.now(),window=this.prefetchWindow,limits=this.prefetchLimits,budget=work.budget;
    if(now-window.since>=60000||now<window.since){window.since=now;window.requests=window.bytes=0}
    if(budget.requests>=limits.requests||budget.bytes+bytes>limits.bytes||window.requests>=limits.perMinute||window.bytes+bytes>limits.bytesPerMinute)throw this.stopError();
    budget.requests++;budget.bytes+=bytes;window.requests++;window.bytes+=bytes;
    this.stats.prefetchRequests++;this.stats.prefetchBytes+=bytes;
  }
  pump(){
    while(this.requestQueue.length){
      const foreground=this.requestQueue.findIndex(x=>!x.work||x.work.promoted),background=foreground<0;
      if(background?(this.activeForeground>0||this.activeBackground>=6):this.activeForeground>=6)return;
      const entry=this.requestQueue.splice(background?0:foreground,1)[0];
      if(entry.work&&!entry.work.promoted&&(entry.work.generation!==this.prefetchGeneration||!this.prefetchAllowed())){entry.reject(this.stopError());continue}
      this.activeRequests++;if(background)this.activeBackground++;else this.activeForeground++;
      entry.resolve({background});
    }
  }
  acquire(work){return new Promise((resolve,reject)=>{this.requestQueue.push({work,resolve,reject});this.pump()})}
  busy(){const seconds=Math.ceil((this.blockedUntil-this.now())/1000);return seconds>0?`表の置き場が混んでいます（あと約${seconds}秒待って再取得）`:''}
  async request(path,headers,consume,work=null,bytes=0){
    const slot=await this.acquire(work);
    const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),this.timeout),origin=this.base+path;
    try{
      let saved=this.urls.get(path);if(saved?.expires&&saved.expires<=this.now()){this.urls.delete(path);saved=null}
      for(let attempt=0;attempt<2;attempt++){
        const busy=this.busy();if(busy)throw Error(busy);
        const url=saved?.url||origin;let res;
        this.reserve(work,bytes);this.stats.requests++;this.stats.bytes+=bytes;
        try{res=await this.fetcher(url,{headers,signal:controller.signal,redirect:'follow',credentials:'omit',referrerPolicy:'no-referrer'})}
        catch(e){if(saved&&attempt===0&&!controller.signal.aborted){if(this.urls.get(path)===saved)this.urls.delete(path);saved=null;continue}throw e}
        if(res.status===429){this.blockedUntil=Math.max(this.blockedUntil,this.now()+1000*retrySeconds(res));res.body?.cancel().catch(()=>{});this.prefetchGeneration++;this.onBusy(this.busy());throw Error(this.busy())}
        if(saved&&attempt===0&&(res.status===401||res.status===403||res.status===404||res.status===410)){
          res.body?.cancel().catch(()=>{});if(this.urls.get(path)===saved)this.urls.delete(path);saved=null;continue;
        }
        const result=await consume(res);
        if(this.blockedUntil&&this.now()>=this.blockedUntil){this.blockedUntil=0;this.onBusy('')}
        if(res.url&&res.url!==origin){const u=new URL(res.url),expires=Number(u.searchParams.get('Expires'))*1000;this.urls.set(path,{url:res.url,expires:expires||null})}
        return result;
      }
    }finally{clearTimeout(timer);this.activeRequests--;if(slot.background)this.activeBackground--;else this.activeForeground--;this.pump()}
  }
  async json(path,work=null){return this.request(path,{},async r=>{if(!r.ok)throw Error(`HTTP ${r.status}`);return boundedJSON(r)},work,524288)}
  validateManifest(m){
    if(m.version!==this.version||m.rules!=='mancala-basic-48'||m.chunk_positions!==CHUNK||m.compression!=='deflate-raw'||!Array.isArray(m.blocks)||(m.version===2&&(!safe(m.dense_max)||m.dense_max>48||m.sparse_page_positions!==SPARSE_PAGE)))throw Error('目録の形式が違います');
    const map=new Map();let prev=-1;
    for(const b of m.blocks){
      if(![b.n,b.A,b.B,b.positions,b.chunks,b.dat_bytes,b.wins].every(safe)||b.n>48||b.A+b.B!==b.n||b.positions!==N6[b.A]*N6[b.B]||b.wins>b.positions||b.n*49+b.A<=prev)throw Error('目録の区画が不正');
      if(m.version===1){if(b.chunks!==Math.ceil(b.positions/CHUNK)||b.dat_bytes<b.chunks)throw Error('目録の区画が不正')}
      else{const sparse=b.n>m.dense_max;if(b.kind!==(sparse?'sparse':'dense')||![b.count,b.published_wins].every(safe)||b.count>b.positions||b.published_wins>b.count||b.published_wins>b.wins||(!sparse&&(b.count!==b.positions||b.published_wins!==b.wins))||b.chunks!==Math.ceil(b.count/(sparse?SPARSE_PAGE:CHUNK))||b.dat_bytes<b.chunks||(!b.count&&b.dat_bytes!==0))throw Error('目録の収録数が不正')}
      prev=b.n*49+b.A;map.set(`${b.A},${b.B}`,b)
    }this.blocks=map;return m
  }
  manifest(work=null){
    if(!this.manifestPromise){
      const task=(async()=>{
        await this.storage();
        const saved=await this.store?.get('manifest.json');
        if(saved)try{const m=this.validateManifest(JSON.parse(new TextDecoder().decode(saved)));this.stats.persistentHits++;return m}catch{void this.store?.delete('manifest.json')}
        const m=this.validateManifest(await this.json('manifest.json',work));
        void this.store?.put('manifest.json',new TextEncoder().encode(JSON.stringify(m)));return m;
      })();
      this.manifestPromise=task.catch(e=>{this.manifestPromise=null;throw e});
    }
    return this.manifestPromise.catch(e=>{if(!work&&e.code==='PREFETCH_STOP')return this.manifest();throw e});
  }
  async range(path,start,end,total,work=null){if(!(safe(start)&&safe(end)&&safe(total)&&start<end&&end<=total))throw Error('不正な範囲');return this.request(path,{Range:`bytes=${start}-${end-1}`},async r=>{const reject=msg=>{r.body?.cancel().catch(()=>{});throw Error(msg)};if(r.status===206){const cr=r.headers.get('Content-Range');if(cr!==`bytes ${start}-${end-1}/${total}`)return reject('Content-Range不一致（CORS設定も確認）');return boundedBytes(r,end-start)}if(r.status===200&&total<=MAX_FULL&&Number(r.headers.get('Content-Length'))===total){const bytes=await boundedBytes(r,total);return bytes.slice(start,end)}return reject(`Range未対応 / HTTP ${r.status}`)},work,total<=MAX_FULL?total:end-start)}
  async cached(key,fn,work=null){
    if(this.cache.has(key)){const x=this.cache.get(key);this.cache.delete(key);this.cache.set(key,x);return x}
    const running=this.inflight.get(key);
    if(running){
      // A real move takes over its speculative index/data read. An exhausted
      // speculative budget must never turn a foreground answer into unknown.
      if(!work&&running.work){running.work.promoted=true;this.pump()}
      try{return await running.task}catch(e){if(e.code==='PREFETCH_STOP'&&(!work||(work.generation===this.prefetchGeneration&&running.work?.generation!==work.generation)))return this.cached(key,fn,work);throw e}
    }
    const holder={work,task:null};
    holder.task=(async()=>{const out=await fn();this.cache.set(key,out);while(this.cache.size>this.cacheSize)this.cache.delete(this.cache.keys().next().value);return out})();
    this.inflight.set(key,holder);try{return await holder.task}finally{if(this.inflight.get(key)===holder)this.inflight.delete(key)}
  }
  queueRange(path,start,end,total,work){
    if(!this.optimize||work)return this.range(path,start,end,total,work);
    return new Promise((resolve,reject)=>{
      this.rangeQueue.push({path,start,end,total,resolve,reject});
      if(this.rangeTimer===null)this.rangeTimer=setTimeout(()=>{this.rangeTimer=null;this.flushRanges()},0);
    });
  }
  flushRanges(){
    const pending=this.rangeQueue.splice(0).sort((a,b)=>a.path.localeCompare(b.path)||a.start-b.start),groups=[];
    for(const part of pending){
      const last=groups.at(-1);
      if(last&&last.path===part.path&&last.total===part.total&&part.start<=last.end+1024&&Math.max(last.end,part.end)-last.start<=262144){last.end=Math.max(last.end,part.end);last.parts.push(part)}
      else groups.push({...part,parts:[part]});
    }
    for(const group of groups){
      this.stats.mergedRanges+=group.parts.length-1;
      this.range(group.path,group.start,group.end,group.total).then(bytes=>{for(const part of group.parts)part.resolve(bytes.slice(part.start-group.start,part.end-group.start))},error=>{for(const part of group.parts)part.reject(error)});
    }
  }
  async verifiedBytes(path,start,end,total,parse,work=null){
    await this.storage();
    const key=`${path}:${start}:${end}:${total}`,saved=await this.store?.get(key);
    if(saved){
      try{if(saved.length!==end-start)throw Error('保存した範囲長が違います');const out=await parse(saved);this.stats.persistentHits++;return out}
      catch{void this.store?.delete(key)}
    }
    const raw=await this.queueRange(path,start,end,total,work),out=await parse(raw);
    // Only validated bytes survive a reload. Format errors and 429 do not.
    void this.store?.put(key,raw);return out;
  }
  async indexBytes(path,size,parse,work){
    if(this.indexBase&&!this.localIndexFailures.has(path)){
      const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),Math.min(this.timeout,1500));
      try{
        const r=await this.fetcher(this.indexBase.replace(/\/$/,'')+'/'+path,{headers:{Range:`bytes=0-${size-1}`},signal:controller.signal,credentials:'omit',redirect:'follow',referrerPolicy:'no-referrer'});
        if(r.status!==206&&r.status!==200){r.body?.cancel().catch(()=>{});throw Error('local index')}
        if(r.status===206&&r.headers.get('Content-Range')!==`bytes 0-${size-1}/${size}`){r.body?.cancel().catch(()=>{});throw Error('local index range')}
        const out=await parse(await boundedBytes(r,size));this.stats.indexHits++;return out;
      }catch{this.localIndexFailures.add(path)}finally{clearTimeout(timer)}
    }
    return this.verifiedBytes(path,0,size,size,parse,work);
  }
  async denseIndex(b,work=null){
    return this.cached(`di:${b.A},${b.B}`,()=>{
      const size=8*(b.chunks+1);
      return this.indexBytes(stem(b)+'.idx',size,raw=>{
        const dv=view(raw),off=new Float64Array(b.chunks+1);
        for(let c=0;c<=b.chunks;c++){off[c]=u64(dv,8*c);if(c&&(off[c]<=off[c-1]||off[c]-off[c-1]>131072))throw Error('区画の索引が不正')}
        if(off[0]!==0||off[b.chunks]!==b.dat_bytes)throw Error('区画の索引が不正');return off;
      },work);
    },work);
  }
  async chunk(b,c,work=null){
    return this.cached(`d:${b.A},${b.B},${c}`,async()=>{
      const path=stem(b);let lo,hi;
      if(this.optimize&&b.kind==='dense'){
        const offsets=await this.denseIndex(b,work);lo=offsets[c];hi=offsets[c+1];
      }else{
        [lo,hi]=await this.verifiedBytes(path+'.idx',8*c,8*c+16,8*(b.chunks+1),raw=>{
          const dv=view(raw),low=u64(dv,0),high=u64(dv,8);
          if(high<=low||high-low>131072||(c===0&&low!==0)||(c===b.chunks-1&&high!==b.dat_bytes))throw Error('区画の索引が不正');return [low,high];
        },work);
      }
      const expected=Math.ceil(Math.min(CHUNK,b.positions-c*CHUNK)/8);
      return this.verifiedBytes(path+'.dat',lo,hi,b.dat_bytes,async raw=>{
        const out=await inflate(raw,expected);if(c===b.chunks-1&&b.positions%8&&out.at(-1)>>(b.positions%8))throw Error('余りビットが不正');return out;
      },work);
    },work);
  }
  async sparseIndex(b,work=null){
    return this.cached(`i:${b.A},${b.B}`,()=>{
      const size=16*b.chunks+8;
      return this.indexBytes(stem(b)+'.idx',size,raw=>{
        const dv=view(raw),first=new Float64Array(b.chunks),off=new Float64Array(b.chunks+1);
        for(let c=0;c<b.chunks;c++){first[c]=u64(dv,16*c);off[c]=u64(dv,16*c+8);if(first[c]>=b.positions||(c&&(first[c]<=first[c-1]||off[c]<=off[c-1])))throw Error('疎索引が不正')}
        off[b.chunks]=u64(dv,16*b.chunks);if(off[0]!==0||off[b.chunks]!==b.dat_bytes||off[b.chunks]<=off[b.chunks-1])throw Error('疎索引の端が不正');return {first,off};
      },work);
    },work);
  }
  async sparsePage(b,c,index,work=null){
    return this.cached(`s:${b.A},${b.B},${c}`,()=>{
      const count=Math.min(SPARSE_PAGE,b.count-c*SPARSE_PAGE),length=8*count+Math.ceil(count/8),lo=index.off[c],hi=index.off[c+1];if(hi-lo>2*length+64)throw Error('疎塊が大きすぎます');
      return this.verifiedBytes(stem(b)+'.dat',lo,hi,b.dat_bytes,async enc=>{
        const raw=await inflate(enc,length),dv=view(raw),ids=new Float64Array(count);
        for(let j=0;j<count;j++){ids[j]=u64(dv,8*j);if(ids[j]>=b.positions||(j&&ids[j]<=ids[j-1]))throw Error('疎塊の番号が不正')}
        const bits=raw.subarray(8*count);if(ids[0]!==index.first[c]||(c+1<b.chunks&&ids.at(-1)>=index.first[c+1])||(count%8&&bits.at(-1)>>(count%8)))throw Error('疎塊の境界が不正');return {ids,bits};
      },work);
    },work);
  }
  async lookup(p,{coverage=false,_work=null,tableEvidence=false}={}){
    const t=terminal(p),{A,B,i}=locate(p);if(t!==null&&!coverage)return {value:t,reason:'ルールで確定'};
    // Complete bundled layers are authoritative; never consume remote quota for them.
    if(this.fallback&&(A+B<=this.fallbackMax||A+B>=this.fallbackSparseMin)){
      const local=await this.fallback.lookup(p,{coverage,tableEvidence});
      return local.value===null?local:{...local,reason:`${local.reason}／同梱表で確定`,fallback:true};
    }
    if(this.early&&A+B>=this.earlyMin){
      const early=await this.early.lookup(p,{coverage,tableEvidence});
      if(early.value!==null||early.absent)return early.absent?early:{...early,reason:`${early.reason}／序盤の同梱表で確定`,fallback:true};
      // A missing optional early file uses the ordinary immutable remote table.
    }
    let result;
    try{await this.manifest(_work);const b=this.blocks.get(`${A},${B}`);if(!b)result={value:t,reason:t!==null?'ルールで確定（表に未収録）':'表に未収録'};
      else if(b.kind==='sparse'){
        let value=null;if(b.count){const index=await this.sparseIndex(b,_work),c=upper(index.first,i);if(c>=0){const {ids,bits}=await this.sparsePage(b,c,index,_work),j=upper(ids,i);if(j>=0&&ids[j]===i)value=(bits[j>>>3]>>(j%8))&1}}
        result=value===null?{value:null,reason:ABSENT,absent:true}:{value,reason:'勝敗表',...(tableEvidence?{tableVerified:true}:{})};
      }else{const c=Math.floor(i/CHUNK),j=i%CHUNK,bytes=await this.chunk(b,c,_work);result={value:(bytes[Math.floor(j/8)]>>(j%8))&1,reason:'勝敗表',...(tableEvidence?{tableVerified:true}:{})}}
    }catch(e){if(_work&&e.code==='PREFETCH_STOP')throw e;result={value:t,reason:`表を読めません：${e.message}${t!==null?'（ルールで確定）':''}`}}
    return result;
  }
  // Hint comparison must not start remote requests or promote speculative work.
  // Read only validated in-memory remote pages, or a bounded number of local chunks.
  hintCached(p){
    const t=terminal(p);if(t!==null)return t;
    const {A,B,i}=locate(p),b=this.blocks?.get(`${A},${B}`);if(!b)return null;
    if(b.kind==='sparse'){
      const index=this.cache.get(`i:${A},${B}`);if(!index)return null;
      const c=upper(index.first,i),page=this.cache.get(`s:${A},${B},${c}`);if(!page)return null;
      const j=upper(page.ids,i);return j>=0&&page.ids[j]===i?(page.bits[j>>>3]>>(j%8))&1:null;
    }
    const c=Math.floor(i/CHUNK),j=i%CHUNK,bytes=this.cache.get(`d:${A},${B},${c}`);
    return bytes?(bytes[j>>>3]>>(j%8))&1:null;
  }
  async hintValue(p,budget,limit){
    const t=terminal(p);if(t!==null)return t;
    const {A,B,i}=locate(p),n=A+B;
    const localOnly=x=>x&&!/^(?:[a-z]+:|\/\/)/i.test(x.base);
    const local=this.fallback&&(n<=this.fallbackMax||n>=this.fallbackSparseMin)?this.fallback:
      this.early&&n>=this.earlyMin?this.early:this;
    const cached=local.hintCached(p);if(cached!==null)return cached;
    if(local!==this&&local===this.early){const remote=this.hintCached(p);if(remote!==null)return remote;}
    if(!localOnly(local))return null;
    if(local.blocks&&!local.blocks.has(`${A},${B}`))return null;
    // Dense chunks share one budget entry. For a sparse index not yet loaded,
    // charge each queried position conservatively (no speculative remote work).
    const b=local.blocks?.get(`${A},${B}`),index=local.cache.get(`i:${A},${B}`);
    const chunk=b?.kind==='sparse'?(index?upper(index.first,i):`p${i}`):b?Math.floor(i/CHUNK):`p${i}`;
    const key=`${local.base}:${A},${B},${chunk}`;
    if(!budget.has(key)){if(budget.size>=limit)return null;budget.add(key)}
    const r=await local.lookup(p);return r.value;
  }
  async actions(p,{tableEvidence=false}={}){
    const result=await Promise.all(moves(p).map(async m=>{const r=await this.lookup(m.board,{tableEvidence});return {...m,value:actionValue(r.value,m.same),reason:r.reason,absent:r.absent,...(tableEvidence?{tableVerified:r.tableVerified===true}:{})}}));
    if(this.autoPrefetch&&this.prefetchActions&&result.length&&result.every(m=>m.value!==null)){
      // Only the I/O order changes: callers still receive the original hole
      // order. A proven winning continuation is the most useful first branch.
      const order=result.filter(m=>m.value===1).map(m=>m.hole);
      this.schedulePrepare(p,{includeCurrent:false,order});
    }
    return result;
  }
  schedulePrepare(p,options={}){
    if(!this.prefetchAllowed()||this.busy())return;
    const board=p.slice(),key=board.join(',')+':'+(options.includeCurrent!==false);
    if(this.preparedKey===key)return;
    this.preparedKey=key;this.prefetchGeneration++;
    if(this.prefetchTimer!==null)clearTimeout(this.prefetchTimer);
    const generation=this.prefetchGeneration;
    this.prefetchTimer=setTimeout(()=>{
      this.prefetchTimer=null;
      this.prefetchTask=this.prepare(board,{...options,_generation:generation}).catch(()=>{});
    },options.delay??80);
    this.prefetchTimer.unref?.();
  }
  async prepare(p,{includeCurrent=true,depth=1,order=[],_generation=null}={}){
    // One generation, one finite budget, no recursive actions() calls. Depth
    // is clamped to one reply so a UI cannot accidentally launch a game tree.
    if(!this.prefetchAllowed()||this.busy())return {requests:0,bytes:0};
    if(_generation===null){if(this.prefetchTimer!==null){clearTimeout(this.prefetchTimer);this.prefetchTimer=null}_generation=++this.prefetchGeneration}
    const budget={requests:0,bytes:0},boards=[],seen=new Set(),legal=moves(p);
    const first=[...order.map(h=>legal.find(m=>m.hole===h)).filter(Boolean),...legal.filter(m=>!order.includes(m.hole))];
    if(includeCurrent)boards.push(...first.map(m=>m.board));
    if(depth>0)for(const m of first)boards.push(...moves(m.board).map(reply=>reply.board));
    const unique=boards.filter(board=>{const key=board.join(',');if(seen.has(key))return false;seen.add(key);return true});
    // Prepare a complete set of up to six sibling values together. Serial
    // lookups leave actions() waiting for its last cold sibling even after
    // several seconds of thinking. The fetch and byte budgets still apply
    // before every individual request, including retries.
    for(let offset=0;offset<unique.length;offset+=6){
      if(_generation!==this.prefetchGeneration||!this.prefetchAllowed()||this.busy())break;
      const results=await Promise.allSettled(unique.slice(offset,offset+6).map(board=>this.lookup(board,{_work:{generation:_generation,budget,promoted:false}})));
      if(results.some(result=>result.status==='rejected'))break;
    }
    return {...budget};
  }
  async idle(){if(this.prefetchTimer!==null)await new Promise(resolve=>setTimeout(resolve,90));await this.prefetchTask;await this.store?.flush()}

}
