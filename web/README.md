# 練習用サイトと公開用の表の道具（web/）

マンカラ・ベーシックの練習用サイトと、勝敗表を公開用の形に変換する道具です。

- 子ども向け「マンカラの もり」（`site/index.html`）と、大人向け「マンカラ研究室」（`site/adult.html`）。
- 静的なサイトです。サーバー側の処理・ログイン・広告・外部の追跡はありません。特定の団体・製品の公式のサイトではありません。
- 練習用サイト（`site/` のプログラム・絵・文章）は、作者の許諾なく、複製・改変・配布をすることはできません（最上位の [`LICENSE-SITE`](../LICENSE-SITE)）。サイトで遊ぶのは自由で、無料です。同梱の勝敗表（`site/data/`・`site/early/`）は CC BY 4.0、`tools/` などのコードは MIT License です。
- 公開しているサイト（大人向け）：https://imaeakira.github.io/mancala-basic-solved/adult.html
- 公開しているサイト（子ども向け）：https://imaeakira.github.io/mancala-basic-solved/
- サイトが読む勝敗表は Hugging Face のデータセット（https://huggingface.co/datasets/imaeakira/mancala-basic-solved ）です。42石以下の全局面と、43〜48石で初期盤面から到達可能な局面を収録しています。形式は [`docs/web-format.md`](docs/web-format.md)、説明は [`docs/dataset-card.md`](docs/dataset-card.md)。
- サイトには20石以下の全局面（225,792,840局面・231区画）の小さい表を同梱しています。公開の表を読めない時も、この表で対局できます。

## 置き場

| 置き場 | 中身 |
|---|---|
| `site/` | サイト本体（ページ・絵・同梱の小さい表・研究結果の中身） |
| `tools/` | 変換（`to_web.py`）・公開の表の照合（`check_kid_openings.py`）・問題や序盤の木や研究結果の生成・手元の試しのサーバー（`serve.py`） |
| `tests/` | 試験（Python・Node・ブラウザー） |
| `docs/` | データセットの説明・公開用の形式・ルールと表の形式の写し |
| `evidence/` | 試験を流すと、記録と画面写真をここに書き出します（開発の時の記録は、公開のリポジトリには入れていません） |

## 手元で動かす

```
python tools/serve.py --port 8765
```

`http://127.0.0.1:8765/` を Chrome か Edge で開きます（`file://` で直接開くと動きません）。終わる時は Ctrl+C。

このまま動かすと、`site/config.mjs` の設定のとおり、同梱の20石以下の表（`site/data/`）だけを読みます。石が21個以上の局面の勝敗は確かめられません。公開の表を読むページは、下の「公開用のページを組み立てる」で作ります。

## 勝敗表を公開用の形に変換する

Python 3.10 以上（標準ライブラリだけ）。入力は、解析器（`solver/`）が作った表と到達一覧です。

```
<表のフォルダ>/
  manifest.tsv
  blocks/nXX/AXX_BXX.bits   # または .bits.z（区画ごとにどちらか1つ）
  reach/manifest.tsv
  reach/nXX/AXX_BXX.u64
```

```
python tools/to_web.py <表のフォルダ> <出力のフォルダ> --dense-max 42 --workers 8 --require-full
```

- 区画ごとに、書き出した物を全部展開して元の表と照合し、1つでも違えば止まります。途中で止まっても、同じコマンドで続きから再開できます。
- すべての区画が済んだ時だけ `v2/manifest.json` と `v2/stats.json` を書き出します。
- 本番の出力は 343,215,869,705局面・19,213,623,206バイト（約19.2GB）でした。

公開の前に、公開の表から各穴1〜4石の4つの初期局面と、それぞれの最初の6着手の勝敗を読み、局面の値と各着手の値が整合するかを確かめます。各穴1〜3石の初期局面と、各穴2石の6着手は、既知の値とも照合します（0 なら合格）。公開用の表に収録したすべての勝敗の値は、上の変換の時に元の表と照合しています（空の疎区画には転記する値がありません）。元の全48石の表そのものは、別に独立の検査器で全局面を検査しています。

```
python tools/check_kid_openings.py <出力のフォルダ>
```

## 公開用のページを組み立てる

公開しているサイトは、次の手順で組み立てたフォルダーです。問題と序盤の木を公開の表から作り、`prepare_pages.py` が `site/` を写して、`config.mjs` を Hugging Face のデータセットの決まったコミット（40桁）の表を読む設定に書き換えます（出力のフォルダは、まだ無い新しいフォルダを指定します）。

公開中のサイトは、データセットのコミット `0673c8a5c39e659e37ad8c9074224670d7c14c5d`（表は `data/`）を読み、表の索引（約6MB）をサイトに同梱して、表を読む時の往復を減らしています（`make_index_bundle.py` と `--indexes`）。最初のコミット `5723b7b3607be81d3e86b05ab5107b27afd23059` は表が `v2/` にあるので、そのコミットで組み立てる時は `--data-folder v2` を付けます。node の試験は、名前が `test_` で始まるファイルだけを渡します（`tests/` には、試験ではない補助のサーバーもあります）。

```
python tools/make_puzzles.py <変換の出力のフォルダ> <問題の JSON> --per-level 200 --attempts 50000 --require-count
python tools/make_opening_tree.py <変換の出力のフォルダ> <序盤の木の JSON> --depth 4 --budget 10000 --require-complete
python tools/make_index_bundle.py <データセットの data フォルダの写し> <索引の束のフォルダ> --dataset imaeakira/mancala-basic-solved --commit 0673c8a5c39e659e37ad8c9074224670d7c14c5d --data-folder data
python tools/prepare_pages.py <ページの出力のフォルダ> --dataset imaeakira/mancala-basic-solved --commit 0673c8a5c39e659e37ad8c9074224670d7c14c5d --data-folder data --indexes <索引の束のフォルダ> --puzzles <問題の JSON> --opening <序盤の木の JSON> --github https://github.com/imaeakira/mancala-basic-solved
python tools/serve.py --directory <ページの出力のフォルダ> --port 8765
```

## 試験

```
python -m unittest discover -s tests -p "test_*.py" -v
node --test tests/test_*.mjs
```

ブラウザーの試験（`tests/test_*_browser.py`）には Playwright（`python -m pip install playwright` と `python -m playwright install chromium`）が要ります。
