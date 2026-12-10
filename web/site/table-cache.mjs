// Optional persistent bytes. Table remains the authority for format validation.
// A single transaction keeps the byte/entry caps valid across tabs and commits.
const BYTE_CACHE_DB='mancala-table-bytes-r1';
const BYTE_CACHE_LIMIT=32*1024*1024;

export function pinnedTableNamespace(base,version=2){
  try{
    const u=new URL(base);
    if(u.protocol!=='https:'||u.hostname!=='huggingface.co'||u.port||u.username||u.password||u.search||u.hash)return null;
    if(!/^\/datasets\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+\/resolve\/[0-9a-f]{40}\/(?:[A-Za-z0-9_-]+\/)+$/i.test(u.pathname))return null;
    return `mancala-basic-48|format=${version}|${u.href}`;
  }catch{return null}
}

export function createPersistentByteCache(namespace,{
  indexedDB:factory,
  databaseName=BYTE_CACHE_DB,
  maxBytes=BYTE_CACHE_LIMIT,
  maxEntries=128,
  openTimeout=80,
  readTimeout=30,
  writeTimeout=500,
  maxPendingWrites=8,
}={}){
  let db=null,disabled=!namespace;
  const pending=new Set();
  const disable=()=>{disabled=true;try{db?.close()}catch{}};
  const limited=(promise,ms,fallback,cancel=()=>{})=>new Promise(resolve=>{
    let done=false;
    const timer=setTimeout(()=>{if(done)return;done=true;disable();try{cancel()}catch{}resolve(fallback)},ms);
    Promise.resolve(promise).then(value=>{if(done)return;done=true;clearTimeout(timer);resolve(value)},()=>{if(done)return;done=true;clearTimeout(timer);disable();resolve(fallback)});
  });
  let opening=Promise.resolve(null);
  if(!disabled){
    try{
      factory??=globalThis.indexedDB;
      if(!factory)disabled=true;
      else opening=new Promise((resolve,reject)=>{
        const req=factory.open(databaseName,1);
        req.onupgradeneeded=()=>{
          const database=req.result;
          const entries=database.createObjectStore('entries',{keyPath:'id'});
          entries.createIndex('order','order',{unique:true});
          database.createObjectStore('meta',{keyPath:'id'});
        };
        req.onerror=()=>reject(req.error||Error('Persistent cache open failed'));
        req.onblocked=()=>reject(Error('Persistent cache blocked'));
        req.onsuccess=()=>{
          const database=req.result;
          if(disabled){database.close();resolve(null);return}
          db=database;
          database.onversionchange=disable;
          resolve(database);
        };
      });
    }catch{disabled=true}
  }
  const ready=disabled?Promise.resolve(null):limited(opening,openTimeout,null);
  const id=key=>namespace+'\n'+key;
  function operation(mode,body,timeout,fallback){
    if(disabled)return Promise.resolve(fallback);
    let transaction;
    const task=ready.then(database=>{
      if(disabled||!database)return fallback;
      return new Promise((resolve,reject)=>{
        transaction=database.transaction(['entries','meta'],mode);
        const entries=transaction.objectStore('entries'),meta=transaction.objectStore('meta');
        let result=fallback;
        transaction.oncomplete=()=>resolve(result);
        transaction.onerror=()=>reject(transaction.error||Error('Persistent cache transaction failed'));
        transaction.onabort=()=>reject(transaction.error||Error('Persistent cache transaction aborted'));
        body(entries,meta,value=>{result=value},transaction);
      });
    });
    return limited(task,timeout,fallback,()=>transaction?.abort());
  }
  const get=key=>operation('readonly',(entries,meta,finish)=>{
    const req=entries.get(id(key));
    req.onsuccess=()=>{
      const row=req.result;
      if(row?.namespace===namespace&&row.bytes instanceof Uint8Array&&row.size===row.bytes.byteLength&&row.size<=maxBytes)finish(row.bytes);
    };
  },readTimeout,null);
  function write(key,bytes){
    return operation('readwrite',(entries,meta,finish,transaction)=>{
      const state=meta.get('totals');
      state.onsuccess=()=>{
        const totals=state.result||{id:'totals',count:0,bytes:0,serial:0};
        const prior=entries.get(id(key));
        prior.onsuccess=()=>{
          if(prior.result){totals.count--;totals.bytes-=prior.result.size}
          totals.count++;totals.bytes+=bytes.byteLength;totals.serial++;
          entries.put({id:id(key),namespace,bytes,size:bytes.byteLength,order:totals.serial});
          const finishWrite=()=>{meta.put(totals);finish(true)};
          if(totals.count<=maxEntries&&totals.bytes<=maxBytes){finishWrite();return}
          const cursor=entries.index('order').openCursor();
          cursor.onsuccess=()=>{
            const row=cursor.result;
            if(!row){transaction.abort();return}
            totals.count--;totals.bytes-=row.value.size;row.delete();
            if(totals.count<=maxEntries&&totals.bytes<=maxBytes)finishWrite();else row.continue();
          };
        };
      };
    },writeTimeout,false);
  }
  function put(key,value){
    if(disabled||!(value instanceof Uint8Array)||value.byteLength>maxBytes||maxEntries<1||pending.size>=maxPendingWrites)return Promise.resolve(false);
    // Own the bytes immediately: a caller may reuse its source buffer meanwhile.
    const task=write(key,new Uint8Array(value));pending.add(task);
    task.then(()=>pending.delete(task),()=>pending.delete(task));return task;
  }
  const remove=key=>operation('readwrite',(entries,meta,finish)=>{
    const state=meta.get('totals');
    state.onsuccess=()=>{
      const totals=state.result||{id:'totals',count:0,bytes:0,serial:0};
      const prior=entries.get(id(key));
      prior.onsuccess=()=>{
        if(prior.result){entries.delete(id(key));totals.count--;totals.bytes-=prior.result.size;meta.put(totals)}
        finish(true);
      };
    };
  },writeTimeout,false);
  const clear=()=>operation('readwrite',(entries,meta,finish)=>{
    const state=meta.get('totals');
    state.onsuccess=()=>{
      const totals=state.result||{id:'totals',count:0,bytes:0,serial:0};
      const request=entries.openCursor();
      request.onsuccess=()=>{
        const cursor=request.result;
        if(!cursor){meta.put(totals);finish(true);return}
        if(cursor.value.namespace===namespace){totals.count--;totals.bytes-=cursor.value.size;cursor.delete()}
        cursor.continue();
      };
    };
  },writeTimeout,false);
  return {get,put,delete:remove,clear,flush:()=>Promise.all([...pending]),close:disable};
}
