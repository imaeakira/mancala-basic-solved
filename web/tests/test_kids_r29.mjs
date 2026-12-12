import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {ALWAYS_HINT_KEY,loadAlwaysHint,saveAlwaysHint,STORAGE_KEY,loadProgress,saveProgress,parseProgress,exportProgress} from '../site/kids-core.mjs';

test('R29 local hint preference is off by default and does not alter old records or exports',()=>{
 const legacy=readFileSync(new URL('./fixtures/r20/record-v1.json',import.meta.url),'utf8');
 const old=parseProgress(legacy),m=new Map(),storage={getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v)};
 saveProgress(storage,old);const before=m.get(STORAGE_KEY),record=exportProgress(old);
 assert.equal(loadAlwaysHint(storage),false);assert.equal(saveAlwaysHint(storage,true),true);
 assert.equal(loadAlwaysHint(storage),true);assert.equal(m.get(ALWAYS_HINT_KEY),'true');assert.equal(m.get(STORAGE_KEY),before);
 assert.deepEqual(parseProgress(record),old);assert.equal(exportProgress(loadProgress(storage)),record);
 saveProgress(storage,parseProgress(legacy));assert.equal(loadAlwaysHint(storage),true);assert.deepEqual(loadProgress(storage),old);
 assert.equal(saveAlwaysHint(storage,false),true);assert.equal(loadAlwaysHint(storage),false);
 assert.equal(m.get(STORAGE_KEY),before);
});
test('R29 storage unavailable or malformed stays safe',()=>{
 const blocked={getItem(){throw Error('unavailable')},setItem(){throw Error('unavailable')}};
 assert.equal(loadAlwaysHint(blocked),false);assert.equal(saveAlwaysHint(blocked,true),false);assert.equal(loadAlwaysHint(null),false);
 for(const v of [null,'false','0','{}','TRUE'])assert.equal(loadAlwaysHint({getItem:()=>v}),false);
});
