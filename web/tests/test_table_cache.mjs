import assert from 'node:assert/strict';
import {test} from 'node:test';
import {createPersistentByteCache,pinnedTableNamespace} from '../site/table-cache.mjs';

const base='https://huggingface.co/datasets/imaeakira/mancala-basic-solved/resolve/'+'a'.repeat(40)+'/data/';
test('persistent identity includes immutable commit, folder and format; mutable/local bases are excluded',()=>{
  const key=pinnedTableNamespace(base,2);
  assert.ok(key.includes(base));
  assert.notEqual(key,pinnedTableNamespace(base.replace('/data/','/v2/'),2));
  assert.notEqual(key,pinnedTableNamespace(base.replace('a'.repeat(40),'b'.repeat(40)),2));
  assert.notEqual(key,pinnedTableNamespace(base,1));
  for(const value of ['./data/v2/',base.replace('a'.repeat(40),'main'),base+'?token=x',base.replace('https:','http:'),base.replace('huggingface.co','example.com')])assert.equal(pinnedTableNamespace(value,2),null);
});
test('missing IndexedDB and disabled namespace quietly preserve no-storage operation',async()=>{
  for(const cache of [createPersistentByteCache(null),createPersistentByteCache('test')]){
    assert.equal(await cache.get('x'),null);
    assert.equal(await cache.put('x',new Uint8Array([1])),false);
    assert.equal(await cache.delete('x'),false);
    assert.equal(await cache.clear(),false);
    await cache.flush();cache.close();
  }
});
test('security denial while opening is optional and is not retried on every lookup',async()=>{
  let calls=0;
  const cache=createPersistentByteCache('test',{indexedDB:{open(){calls++;throw new DOMException('denied','SecurityError')}}});
  assert.equal(await cache.get('x'),null);
  assert.equal(await cache.put('x',new Uint8Array([1])),false);
  assert.equal(await cache.get('x'),null);
  assert.equal(calls,1);
});
test('stalled open has a deadline and never makes a lookup hang',async()=>{
  const request={};
  const cache=createPersistentByteCache('test',{indexedDB:{open(){return request}},openTimeout:20,readTimeout:15});
  const start=performance.now();assert.equal(await cache.get('x'),null);
  assert.ok(performance.now()-start<250);
  assert.equal(await cache.put('x',new Uint8Array([1])),false);
  let closed=false;
  request.result={close(){closed=true}};request.onsuccess();assert.equal(closed,true);
});
test('quota or transaction denial disables optional storage without a failed lookup',async()=>{
  let calls=0,closed=false;
  const factory={open(){const req={};queueMicrotask(()=>{
    req.result={close(){closed=true},transaction(){calls++;throw new DOMException('quota','QuotaExceededError')}};
    req.onsuccess();
  });return req}};
  const cache=createPersistentByteCache('test',{indexedDB:factory});
  assert.equal(await cache.put('x',new Uint8Array([1,2])),false);
  assert.equal(await cache.get('x'),null);assert.equal(calls,1);assert.equal(closed,true);
});
