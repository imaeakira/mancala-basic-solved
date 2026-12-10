import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  adultOfficialHoleNumber,
  adultOfficialSlotNumber,
  adultOfficialPathText,
} from '../site/app.mjs';

// With the first player fixed at the bottom, the mover's six holes and goals
// map to the official physical numbering, even after the turn changes.
assert.deepEqual(Array.from({length:6},(_,h)=>adultOfficialHoleNumber(h,0,0)),[1,2,3,4,5,6]);
assert.deepEqual(Array.from({length:6},(_,h)=>adultOfficialHoleNumber(h,1,0)),[8,9,10,11,12,13]);
assert.deepEqual(Array.from({length:14},(_,slot)=>adultOfficialSlotNumber(slot,0,0)),[1,2,3,4,5,6,7,8,9,10,11,12,13,14]);
assert.deepEqual(Array.from({length:14},(_,slot)=>adultOfficialSlotNumber(slot,1,0)),[8,9,10,11,12,13,14,1,2,3,4,5,6,7]);
assert.deepEqual(Array.from({length:14},(_,slot)=>adultOfficialSlotNumber(slot,1,1)),[1,2,3,4,5,6,7,8,9,10,11,12,13,14]);
const initial=Array(12).fill(4);
assert.equal(adultOfficialPathText(initial,'35',0),'3 → 5'); // hole 3 ends in goal 7; same player continues
assert.equal(adultOfficialPathText(initial,'11',0),'1 → 8'); // first player passes; second player uses official 8
assert.equal(adultOfficialPathText(initial,[],0),'初期盤面');
assert.throws(()=>adultOfficialHoleNumber(6,0,0));
assert.throws(()=>adultOfficialSlotNumber(14,0,0));
const publication=JSON.parse(await readFile(new URL('../site/content/research-publication.json',import.meta.url),'utf8'));
const publicationText=JSON.stringify(publication);
assert(!/[穴ゴール①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭]/.test(publicationText),'研究結果の公開データに盤の穴番号がある場合は、生成道具も公式番号に合わせる');
console.log('PASS R12 official hole/goal numbering and turn-aware opening paths');
