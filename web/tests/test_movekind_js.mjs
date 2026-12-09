// 着手の種類（終局・連続着手・相手へ手番）の判定と、画面の表示がその判定を通していることの試験。
// 2026-12-08 の独立レビュー（必修 M1）：自陣が空になる勝ち手を「連続着手」と表示していた。
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {INITIAL,sow,moveKind,terminal} from '../site/model.mjs';

test('終局を連続着手より先に判定する', () => {
  const k = (b, h) => moveKind(sow(b, h));
  // 最後の1個が自分のゴールに入り、自陣が空になる → 終局（着手した人の勝ち）
  assert.equal(k([0,0,0,0,0,1, 1,0,0,0,0,0], 5), 'end');
  // 最後の1個が相手の穴に入り、自陣が空になる → 終局
  assert.equal(k([0,0,0,0,0,2, 1,0,0,0,0,0], 5), 'end');
  // 最後の1個が自分のゴール・自陣に石が残る → 連続着手
  assert.equal(k([0,0,0,0,1,1, 1,0,0,0,0,0], 5), 'again');
  // 最後の1個が相手の穴・自陣に石が残る → 相手へ手番
  assert.equal(k([...INITIAL], 0), 'pass');
});

test('すべての着手で、終局の判定は着手の後の盤の終局と一致する', () => {
  // 自陣に1穴だけ石がある盤（ゴールで終わって自陣が空になる手・相手の穴で終わって自陣が空になる手を必ず含む）と、
  // 再現できる乱数の盤で、moveKind が end を返すのは着手の後が終局のときだけであることを確かめる
  const boards = [];
  for (let h = 0; h < 6; h++) for (let k = 1; k <= 14; k++) { const b = Array(12).fill(0); b[h] = k; b[6] = 1; boards.push(b); }
  let s = 2463534242;
  const rnd = n => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return (s >>> 0) % n; };
  for (let i = 0; i < 20000; i++) boards.push(Array.from({length: 12}, () => rnd(3) ? 0 : rnd(6)));
  let checked = 0, ends = 0, endsAgain = 0;
  for (const b of boards) {
    if (terminal(b) !== null) continue;
    for (let h = 0; h < 6; h++) {
      if (!b[h]) continue;
      const m = sow(b, h), kind = moveKind(m), end = terminal(m.board) !== null;
      assert.equal(kind === 'end', end);
      if (!end) assert.equal(kind === 'again', m.same);
      if (end) { ends++; if (m.same) endsAgain++; }
      checked++;
    }
  }
  assert.ok(checked > 1000 && endsAgain > 0 && ends > endsAgain, `checked=${checked} ends=${ends} endsAgain=${endsAgain}`);
});

test('画面のコードは same から直接表示の文字を選ばない（moveKind を通す）', async () => {
  const src = await readFile(new URL('../site/app.mjs', import.meta.url), 'utf8');
  assert.equal(/\.same\s*\?\s*['`]/.test(src), false, 'app.mjs に m.same?\'…\' の形の表示がある（moveKind を使う）');
});
