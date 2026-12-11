import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {exportAdultRecord,parseAdultRecord,replaceAdultRecord,adultRestoreMatch,ADULT_MATCH_STORAGE_KEY,ADULT_SOLVED_STORAGE_KEY} from '../site/app.mjs';
const puzzles=JSON.parse(await readFile(new URL('../site/content/puzzles.json',import.meta.url),'utf8')).puzzles;
const key=p=>`${p.id}:${p.board.join(',')}`;
const match={version:1,rules:'mancala-basic-48',start:Array(12).fill(4),initialTurn:0,human:0,level:3,moves:[3,6]};
const childRecord=await readFile(new URL('./fixtures/adult_r23/kids-record.json',import.meta.url),'utf8');
const solved=[key(puzzles[0]),key(puzzles[1])],text=exportAdultRecord(solved,match);
class Store extends Map{getItem(k){return this.get(k)??null}setItem(k,v){this.set(k,v)}removeItem(k){this.delete(k)}}
test('portable adult record validates and restores the same two existing storage formats, replacing rather than merging',()=>{
 const old=new Store([[ADULT_SOLVED_STORAGE_KEY,JSON.stringify([key(puzzles[2])])],[ADULT_MATCH_STORAGE_KEY,JSON.stringify({...match,moves:[3]})],['mancala-kids-r3','unchanged']]);
 const parsed=parseAdultRecord(text);assert.deepEqual(parsed.solved,solved);assert.deepEqual(parsed.match,match);
 const restored=adultRestoreMatch(parsed.match);assert.equal(restored.history.length,2);assert.deepEqual(restored.goals,[2,0]);
 assert.deepEqual(replaceAdultRecord(old,text),parsed);assert.deepEqual(JSON.parse(old.getItem(ADULT_SOLVED_STORAGE_KEY)),solved);assert.deepEqual(JSON.parse(old.getItem(ADULT_MATCH_STORAGE_KEY)),match);assert.equal(old.getItem('mancala-kids-r3'),'unchanged');
 assert.equal(exportAdultRecord(parsed.solved,parsed.match),text);replaceAdultRecord(old,exportAdultRecord([],null));assert.equal(old.getItem(ADULT_MATCH_STORAGE_KEY),null);assert.equal(old.getItem(ADULT_SOLVED_STORAGE_KEY),'[]');
});
test('invalid / children / single-game / invalid replay / terminal / duplicate keys never change either key',()=>{
 const store=new Store([[ADULT_SOLVED_STORAGE_KEY,'[]'],[ADULT_MATCH_STORAGE_KEY,JSON.stringify(match)]]),before=[...store],valid=JSON.parse(text);
 for(const invalid of ['{',childRecord,JSON.stringify(match),...[
  {...valid,version:2},{...valid,match:undefined},{...valid,solved:[solved[0],solved[0]]},{...valid,solved:['L1-0001:49,0,0,0,0,0,0,0,0,0,0,1']},{...valid,match:{...match,moves:[3,3]}},{...valid,match:{...match,level:5}},{...valid,match:{...match,start:[0,0,0,0,0,1,0,0,0,0,0,1],moves:[6]}}
 ].map(JSON.stringify)]){assert.throws(()=>replaceAdultRecord(store,invalid));assert.deepEqual([...store],before)}
});
test('a failed second storage write rolls back the first without touching other keys',()=>{
 const store=new Store([[ADULT_SOLVED_STORAGE_KEY,'[]'],[ADULT_MATCH_STORAGE_KEY,JSON.stringify({...match,moves:[3]})],['other','safe']]),before=[...store];let fail=true;const write=store.setItem.bind(store);store.setItem=(k,v)=>{if(k===ADULT_MATCH_STORAGE_KEY&&fail){fail=false;throw Error('quota')}write(k,v)};
 assert.throws(()=>replaceAdultRecord(store,text),/元の記録を維持/);assert.deepEqual([...store],before);
});
