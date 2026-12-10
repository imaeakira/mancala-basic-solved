# 公開用データ形式

ルール・区画・番号・勝敗の定義は `rules.md` と `format.md` v1/v1.1 が正本。1=手番の人の勝ち、0=負け。手番が移る着手は子の値を反転する。目録の `version` は形式の番号で、この形式は 2（開発の途中で使った、密な区画だけの形式 1 と区別するため。形式 1 は `web/docs/web-format-v1.md` に保存）。形式 2 は、形式 1 の密な区画を同じバイト列のまま残し、疎な区画を追加する。全整数は特記がなければ符号なし64bit little-endian（以下 u64）。HTTP Range の終端は inclusive、ファイル範囲の記述 `[lo,hi)` は exclusive。圧縮は独立した raw deflate (RFC 1951)。

## 1. 置き方と目録

Hugging Face のデータセットでは、表のファイルを `data/` に置く（公開した最初のコミットでは `v2/` に置いていた。名前だけを変え、中身は同じ）。

```
data/manifest.json
data/stats.json
data/n00/A00_B00.idx
data/n00/A00_B00.dat
...
data/n48/A24_B24.idx
data/n48/A24_B24.dat
```

練習用サイトの読み込みの部品（`web/site/data.mjs`）は、`DATA_BASE`（コミット固定の resolve URL の末尾 `/` まで。開発は `./data/`）の後ろに、設定 `DATA_FOLDER` のフォルダー名を足して読む（公開は `data`、開発の同梱の小さい表は `v2`）。同梱の小さい表は `web/site/data/v2/` にある。

公開しているサイトは、表を `data/` に置いたコミット `0673c8a5c39e659e37ad8c9074224670d7c14c5d` に固定している（それより前は、表を `v2/` に置いていた最初のコミット `5723b7b3607be81d3e86b05ab5107b27afd23059` に固定していた）。公開のサイトは、全部の区画の索引（約6.6MB・`web/tools/make_index_bundle.py` で同じコミットに結び付けて作る）と、45〜48石の表（約1.3MB・`web/site/early/v2/`・公開した表と同じバイト）も同梱し、そこにある物は Hugging Face へ取りに行かない。組み立ては `web/tools/prepare_pages.py`（`--data-folder data` と `--indexes`）。

目録の例（説明用）：

```json
{"version":2,"rules":"mancala-basic-48","chunk_positions":524288,"sparse_page_positions":4096,"compression":"deflate-raw","dense_max":42,"blocks":[{"n":0,"A":0,"B":0,"positions":1,"wins":1,"kind":"dense","count":1,"published_wins":1,"chunks":1,"dat_bytes":3,"source_sha256":"..."}]}
```

`blocks` は元の全局面目録と同じ順、n 昇順、その中で A 昇順。`positions,wins,source_sha256` は元の区画全体の値。`count,published_wins` は公開された局面数・勝ち数。`kind` は n<=dense_max なら `dense`、他は `sparse`。`chunks` は塊数、`dat_bytes` は dat の総バイト数。疎区画は `reach_sha256` も持つ（空区画は null）。`source_sha256` と `reach_sha256` は検証のための情報。空の疎区画は count=chunks=dat_bytes=published_wins=0、idx/dat を作らず目録に明記する。元の目録にない区画は未取得・開発用の範囲外と扱う（到達不能とは判定しない）。

本番の密区画は n=0..42（全946区画）。疎区画は n=43..48（全279区画のうち reach 目録の非空区画にファイル）。本番の作成は `--require-full` を必須とし、全1,225区画および追補 v1.1 の各層到達数と照合する。小表は任意の境界を使って試験可能。reach 自体の完全性は解析器側の責任で、変換器は追補の個数・昇順・重複なし・範囲・SHA・値の転記を確認する。

## 2. 密区画（v1 のまま）

塊 c は区画番号 `[c*524288,min((c+1)*524288,positions))`。展開後は LSB 先のビット列、最大65,536バイト。最終余りビットは0。idx は chunks+1 個の u64 の列、先頭0、末尾 dat_bytes、厳密増加。dat は各 raw-deflate 塊を順番に連結。i を求め c=floor(i/524288)、j=i%524288 として、idx `[8c,8c+16)`、dat `[offset[c],offset[c+1])` の2 Range を読み、展開後のビット j を返す。密区画は count=positions、published_wins=wins。

## 3. 疎区画（番号列を区画内で4,096件ずつに分ける）

reach の昇順・重複なし u64 列をその順で切る。塊 c の件数 `k=min(4096,count-4096*c)`。各塊を次の**非圧縮**バイト列として作り、1回の raw deflate で圧縮する。

- 先頭 8*k バイト：元の区画番号 i を k 個、そのまま u64 LE で並べる。
- 後続 ceil(k/8) バイト：対応する元の全局面表の値、塊内番号 j=0..k-1 を LSB 先で詰める。末尾余りビットは0。

最大展開長は 33,280 バイト。dat は密区画と同じく独立した圧縮塊の連結。

idx は `first[0], offset[0], first[1], offset[1], ..., first[chunks-1], offset[chunks-1], offset[chunks]` を u64 で並べる（16*chunks+8 バイト）。first は各塊の最初の区画番号、厳密増加。offset は厳密増加、先頭0、末尾 dat_bytes。空区画にはファイルがない。

1. manifest から対象区画を探す。count=0 なら未収録（通信なし）。
2. idx 全体を1 Range で取り、各 first の配列を二分探索する。first[c]<=i を満たす最大の c。最初の first 未満なら未収録。索引はキャッシュする。
3. dat の `[offset[c],offset[c+1])` を1 Range で取り、展開して先頭の番号列を二分探索する。完全一致しなければ未収録。一致した j のビットを返す。別塊を探す必要はない。

従って目録取得後は初回でも最大2 Range、区画索引取得後は最大1 Range、塊がキャッシュ済みなら0。未収録と通信・形式エラーは区別する。終局の勝敗はルールから確定できるが、自由盤面で収録範囲を調べるときは疎区画の所属も調べる。

## 4. 全件照合と再開

密区画は出力の全塊を再展開し、元目録の SHA-256・勝ち数・バイト数・余りビットと照合。疎区画は出力の全塊を再展開し、番号列の連結が元の reach u64 ファイルとバイト単位で一致し、元目録の SHA-256 であること、各ビットが元の全局面ビット列と一致することを検査する。非空疎区画の元の全局面ファイルも最後までストリームで検査する。空疎区画には転記値がないので元ファイルの全ハッシュ再検査はしない（全局面統計は元目録を使用）。

変換中は目録なし。検査済みの区画ごとに `.v2-work/` に入出力識別子と出力ファイルのSHAを保存する。再開時は同一の元目録・reach目録・圧縮設定・zlib版を要求し、入力のパス/サイズ/更新時刻と出力SHAの一致する検査済み区画のみ再利用する。それ以外は当該区画を再変換し全件再検査。全区画の終了後に stats、manifest の順で一時ファイルから置換する。入力のファイルは変換中に書き換えない。同一内容・同一zlib版・同一levelならワーカー数にかかわらず同一の公開ファイル群となる。完全な再検査を行いたい場合は空の別出力先を指定する。

## 5. stats と容量

stats の `positions,wins,layers[].positions,wins` は元目録に載る全局面の統計。`published_positions,published_wins` は公開集合、`published_bytes` と `layers[].bytes` は idx/dat の合計。`complete` は元目録の区画の完全性であって全局面を公開している意味ではない。`initial.value,moves` は公開表で引いた値。`initial.moves[].value` は着手者視点。

42石以下の全局面は343,006,888,770（非圧縮ビット列約42.876GB、idx 約5.24MB）。疎な6層の合計208,980,935局面。疎な番号列1,671,847,480バイト、値約26.12MB、idx 約0.82MB（区画ごとの切上げ分を除く）。raw deflate 圧縮後は元表次第。密区画が40%に圧縮されれば約17.15GB、疎区画は圧縮前約1.70GBで、合わせて約18GB前後〜19GBの目安。本番の v2 では、idx と dat の合計は 19,213,623,206 バイト（約19.2GB・17.9GiB）だった（`v2/stats.json` の `published_bytes`）。変換時間はここには記録していない。ファイル数は最大2,452（idx/dat と manifest/stats）、1層最大98ファイル。GBは10進。
