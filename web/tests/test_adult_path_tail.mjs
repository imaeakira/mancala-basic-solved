// 研究結果の序盤の木の手順の表示（11手を超えると最後の8手に縮める所）の試験（node tests/test_adult_path_tail.mjs）。
// 12/10：R12 で手順の表示が公式の番号のために初期盤面から指し直す形になり、縮めた最後の8手だけを初期盤面から指し直していた。
// 公開中のサイトで、勝ち筋の木を17手目まで進めると「空の穴・不正な着手」で止まった（止まらない手順でも、縮めた表示の番号が違った）。
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { adultOfficialPathText, adultOfficialPathTail } from '../site/app.mjs';
import { INITIAL, moves, terminal } from '../site/model.mjs';

const initial = Array(12).fill(4);

// 1 公開中のサイトで止まった手順（勝ち筋の木・後手は最初の応手）。縮めた表示は、全部の表示の最後の8手と同じ
const stuck = '36151641652653616';
const full = adultOfficialPathText(initial, stuck, 0).split(' → ');
assert.equal(full.length, 17);
assert.equal(adultOfficialPathTail(initial, stuck, 8), full.slice(-8).join(' → '));
assert.throws(() => adultOfficialPathText(initial, stuck.slice(-8), 0), /空の穴/); // 前の形（最後の8手だけを指し直す）は止まる
assert.equal(adultOfficialPathTail(initial, '35', 8), '3 → 5');
assert.equal(adultOfficialPathTail(initial, '', 8), '初期盤面');

// 2 ランダムな合法の手順（終局まで・200本）で、どの長さでも止まらず、全部の表示の最後の8手と同じ。後手の手は 8〜13 で出る
let seed = 12345;
const rand = n => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed % n; };
let checked = 0;
for (let k = 0; k < 200; k++) {
  let board = [...INITIAL], path = '';
  while (terminal(board) === null && path.length < 120) {
    const ms = moves(board);
    const m = ms[rand(ms.length)];
    path += String(m.hole + 1);
    board = m.board;
    if (path.length > 10) {
      const labels = adultOfficialPathText(initial, path, 0).split(' → ');
      const tail = adultOfficialPathTail(initial, path, 8);
      assert.equal(tail, labels.slice(-8).join(' → '), path);
      assert(tail.split(' → ').every(x => /^(?:[1-6]|8|9|1[0-3])$/.test(x)), tail);
      checked++;
    }
  }
}
assert(checked > 1000, `確かめた長さが少ない ${checked}`);

// 3 序盤の木の手順の表示は、縮める時も手順の全部から番号を決める（一部だけを指し直す書き方に戻さない）
const app = await readFile(new URL('../site/app.mjs', import.meta.url), 'utf8');
assert(!/pathText\(\s*path\.slice\(/.test(app), '手順の一部だけを初期盤面から指し直して表示している');
assert(app.includes("adultOfficialPathTail(Array(12).fill(d.initial),path,8)"), '序盤の木の縮めた手順の表示が adultOfficialPathTail を使っていない');
console.log(`PASS adult opening-tree path tail（ランダムな手順 ${checked} か所）`);
