// 12/11 に決めた対局の相手の説明：ドロップダウンは「上級：8手先を読む」（最大などを付けずに簡潔に。正確な中身は「強さの違い」）。
// 上級の説明から「勝敗表は使いません。」を外す。達人の説明は「勝敗表を基に最善手を選びます。」とし、当たり前の断り書き4つを外す。
// 表を読めない時の代行の文は達人の話なので、全体の注意書きではなく達人の説明の中に置く。
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {adultOpponentLevels} from '../site/app.mjs';
const FALLBACK = '通信の失敗や勝敗表の配信元の混雑などで表を読み込めず、最善手が確認できない場合は上級の読み（最大8手先）で代行します。';
test('opponent labels and descriptions follow the owner decision', async () => {
  const byName = Object.fromEntries(adultOpponentLevels.map(x => [x.label.split('：')[0], x]));
  assert.equal(byName['上級'].label, '上級：8手先を読む');
  assert.doesNotMatch(byName['上級'].detail, /勝敗表は使いません/);
  const master = byName['達人'].detail;
  assert.match(master, /^勝敗表を基に最善手を選びます。/);
  for (const gone of ['1手で勝つ手を優先', '手番を渡す手のうち', '比較できる手がなければ最初の合法手を選びます', '負けの局面から必ず勝てるわけではありません', '勝敗表で最善手が確認できれば']) assert.ok(!master.includes(gone), gone);
  assert.ok(master.includes(FALLBACK), '代行の文は達人の説明の中');
  const app = await readFile(new URL('../site/app.mjs', import.meta.url), 'utf8');
  assert.equal(app.split(FALLBACK).length - 1, 1, '代行の文は1か所（達人の説明）だけ');
});
