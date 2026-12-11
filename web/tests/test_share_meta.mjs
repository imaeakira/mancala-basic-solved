// 共有用の設定（og:〜・twitter:card）と共有用の画像（1200×630 の PNG）が、2つのページで消えたり食い違ったりしないことを確かめる（12/11 に足した）。
// ほかのサイトや SNS にリンクを貼った時のサムネイルに使われる。og:image と og:url は、公開先（GitHub Pages）の絶対の URL で書く（多くの共有先は相対の URL を読まない）。
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const root = new URL('../site/', import.meta.url);
const SITE = 'https://imaeakira.github.io/mancala-basic-solved/';
const meta = (html, key) => {
  const all = [...html.matchAll(new RegExp(`<meta\\s+(?:property|name)="${key.replace(/[.:]/g, '\\$&')}"\\s+content="([^"]*)"\\s*/?>`, 'g'))];
  assert.equal(all.length, 1, `${key} が1つだけある`);
  return all[0][1];
};
for (const [page, url, image] of [['index.html', SITE, 'share/kids.png'], ['adult.html', SITE + 'adult.html', 'share/adult.png']]) {
  test(`share card settings for ${page}`, async () => {
    const html = await readFile(new URL(page, root), 'utf8');
    const head = html.slice(0, html.indexOf('</head>'));
    assert.equal(meta(head, 'og:title'), head.match(/<title>([^<]*)<\/title>/)[1]);
    assert.ok(meta(head, 'og:description').length >= 10);
    assert.equal(meta(head, 'og:type'), 'website');
    assert.equal(meta(head, 'og:locale'), 'ja_JP');
    assert.equal(meta(head, 'og:url'), url);
    assert.equal(meta(head, 'og:image'), SITE + image);
    assert.equal(meta(head, 'og:image:width'), '1200');
    assert.equal(meta(head, 'og:image:height'), '630');
    assert.ok(meta(head, 'og:image:alt').length >= 5);
    assert.equal(meta(head, 'twitter:card'), 'summary_large_image');
    const png = await readFile(new URL(image, root));
    assert.equal(png.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
    assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [1200, 630]);
    assert.ok(png.length < 1_000_000, '共有先が読みやすい大きさ（1MB 未満）');
  });
}
