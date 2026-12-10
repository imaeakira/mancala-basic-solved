# 公開用のデータの形（練習用サイトが読む形・v1）

全局面の勝敗の表（`docs/format.md` の区画のビット列）を、静的な置き場（HTTP の Range 要求が使える所）に置き、
ブラウザーから1局面ずつ引けるようにするための形です。区画を一定の大きさの塊に分けて、塊ごとに圧縮します。

## 置き方

- 置き場の根の URL を `DATA_BASE` とする（例：開発中は `./data/`、公開時は大きいファイルを置ける置き場）。
- `DATA_BASE/v1/manifest.json`：
  ```json
  {"version":1, "rules":"mancala-basic-48", "chunk_positions":524288, "compression":"deflate-raw",
   "blocks":[{"n":0,"A":0,"B":0,"positions":1,"chunks":1,"dat_bytes":3,"wins":1}, ...]}
  ```
  `blocks` は `docs/format.md` の目録と同じ順（n の昇順、同じ n の中では A の昇順）。
- 区画ごとに2つのファイル：
  - `DATA_BASE/v1/nXX/AXX_BXX.idx`：(chunks + 1) 個の符号なし64ビット整数（リトルエンディアン）。塊 c の圧縮データは `.dat` の [idx[c], idx[c+1]) バイト。
  - `DATA_BASE/v1/nXX/AXX_BXX.dat`：塊ごとに raw deflate（RFC 1951・ヘッダー無し）で圧縮したものを、塊の順に連結したもの。
- 塊 c は区画の番号 [c × 524288, min((c + 1) × 524288, positions)) の局面を受け持つ。展開すると、その範囲のビットを `docs/format.md` と同じ並び（LSB 先・余りのビットは 0）で ⌈範囲の長さ / 8⌉ バイト（最大 65,536 バイト）。

## 1局面の引き方

1. 局面 (a, b) から区画 (A, B) と番号 i を求める（`docs/format.md` の順位）。
2. c = ⌊i / 524288⌋。`.idx` の [8c, 8c + 16) バイトを Range 要求で取り、2つの数 (o1, o2) を得る。
3. `.dat` の [o1, o2) バイトを Range 要求で取り、`DecompressionStream('deflate-raw')` で展開する。
4. j = i mod 524288。展開した塊の第 ⌊j / 8⌋ バイトの下位から (j mod 8) 番目のビットが値（1 = 手番の人の勝ち）。

塊と `.idx` は、ブラウザーの中で使い回してよい（同じ塊の局面は1回の取得で引ける）。

## 照合

変換の道具は、変換の後に全塊を展開し直して元の区画の SHA-256（`docs/format.md` の目録の値）と一致することを確かめる。

> **2026-12-08 追記**：置き場は **Hugging Face の公開データセット**に決まった。resolve の URL は CDN へ 302 で移り、どちらの段にも CORS の許可が付き、206 で一部分を返すことを実測で確かめた（CDN の署名つき URL は約1時間で切れる・匿名の resolve は IP ごとに5分あたり 3,000 回まで）。43石以上の層を「初期局面から到達できる局面だけ」にする疎な形は、v2 として足した（`docs/format.md` の追補 v1.1）。
