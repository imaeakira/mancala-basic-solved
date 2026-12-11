// 12/11：研究結果の「全層を表示」のボタンを広げる指定が研究結果の3（#result-heuristics）に限った書き方だったため、
// 第21回で同じ選び方の部品を研究結果の4に使った時、そのボタンが正方形の「−」「＋」と同じ幅44px・大きい字のままになり、字が縦に並んだ。
// ボタンに名前（result-all-layers）を付け、節を問わず同じ形にした。この試験は、作り直しで名前や指定が抜けないことを確かめる
// （実際の大きさは ops/site_checks/check_picker_buttons.py が Chrome で測る）。
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const root = new URL('../site/', import.meta.url);
test('every 全層を表示 button carries result-all-layers, styled for any section', async () => {
  const app = await readFile(new URL('app.mjs', root), 'utf8'), css = await readFile(new URL('style.css', root), 'utf8');
  const starts = [...app.matchAll(/btn\('全層を表示',/g)].map(m => m.index);
  assert.equal(starts.length, 1, `第3節の全層を表示のボタンだけが残る（${starts.length}）`);
  for (const i of starts) {
    const call = app.slice(i, i + 160).split(/(?<=.)btn\(/)[0];
    assert.match(call, /,'result-all-layers'\)/, call);
  }
  assert.match(css, /\.result-number-picker button\.result-all-layers\{[^}]*width:auto/);
  assert.doesNotMatch(css, /#result-[a-z-]+ \.result-number-picker button:last-child/);
});
