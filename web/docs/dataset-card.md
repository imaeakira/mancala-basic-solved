---
pretty_name: マンカラ・ベーシックの完全勝敗表（6穴4石）
license: cc-by-4.0
language:
- ja
- en
size_categories:
- 100B<n<1T
annotations_creators:
- machine-generated
source_datasets:
- original
tags:
- mancala
- board-games
- game-solving
- solved-games
- retrograde-analysis
- endgame-tablebase
- game-theory
- combinatorial-games
- perfect-information
configs:
- config_name: summary
  data_files:
  - split: full
    path: viewer/summary.csv
  default: true
- config_name: opening
  data_files:
  - split: full
    path: viewer/opening.csv
---

# マンカラ・ベーシックの完全勝敗表（6穴4石）

英語の説明は、このページの下にあります（English description is [below](#english)）。

片側に6つの穴が並び、どの穴にも石が4個ずつ（計48個）入った盤から始めるマンカラ・ベーシックで、初期盤面から現れ得るすべての局面の勝敗を収めた表です。双方が最善を尽くしたときに、手番の人が勝つか負けるかが分かります。教育・研究・再現できるゲームの解析のために公開しています。特定の団体・製品の公式データではありません。

ルールは、公益財団法人 日本レクリエーション協会の「マンカラ・ベーシック」の遊び方（[PDF](https://recreation.or.jp/WP_ORJP/wp-content/uploads/mancala_basic.pdf)）に基づきます。説明書に書かれていない細部の決め方を含めて、`docs/rules.md` が正本です。

## 結果

初期盤面は、双方が最善を尽くせば**先手の勝ち**です。先手の最初の手番の指し方（最後の石がゴールに入って続けて指す手を含めて10通り）のうち、勝てるのは ③→⑤ と ③→⑥ の2通りだけで、ほかの8通りは後手の勝ちになります（練習用サイトと同じ公式マニュアルの番号：手前の陣は左から1〜6番、右のゴールは7番、奥の陣は右から8〜13番、左のゴールは14番。ここでは先手を手前に置きます）。

## 収録範囲

| 盤上の石 | 収録した局面 |
|---|---|
| 42個以下 | すべての並び（343,006,888,770局面。初期盤面から到達可能な局面は、すべてこの中に含まれます。そのうち到達可能なのは 130,335,884,226局面・38.00%） |
| 43〜48個 | 初期盤面から到達可能な局面だけ（208,980,935局面） |

初期盤面から到達可能な局面は、48個以下の全体で 130,544,865,161局面（全局面の約9.33%）です。数え方と、石の数ごとの数は [GitHub の research/reach42/results](https://github.com/imaeakira/mancala-basic-solved/tree/main/research/reach42/results) にあります。42個以下の到達可能な数は1つの道具だけの数で、別の実装での照合はしていません（43〜48個の数は、別々の2つの実装で一致しています）。

勝敗の値は、手番の人から見て 1＝勝ち、0＝負けです。ゴールの石は得点ではありません（自分の側の6つの穴を先に空にした人の勝ち）。43〜48個で表に無い局面は、初期盤面から到達できない局面です（負けという意味ではありません）。42個以下は、到達できない並びも含めてすべてを収めているので、盤を自由に置いた局面の勝敗も分かります。

## Dataset Viewer で見られる表

表の本体は、必要な部分だけを読むための独自の形式（下の「ファイルと読み方」）なので、Dataset Viewer では本体から作った次の2つの小さな表を見られます（作る道具は GitHub の `web/tools/make_viewer_tables.py`）。

- `summary`（1,097行）：盤上の石の数と、両側の石の分かれ方ごとの、収録した局面の数と手番の人の勝ちの数です。
  - `stones_on_board`＝盤上の石、`mover_side_stones`＝手番の人の側の石、`opponent_side_stones`＝相手の側の石、`positions`＝収録した局面の数、`mover_wins`＝手番の人の勝ちの数、`mover_win_rate`＝その割合。
  - `coverage` は、`all arrangements`＝すべての並び、`reachable from the initial position`＝初期盤面から到達可能な局面だけ、です。
- `opening`（5,958行）：初期盤面から、すべての指し方で5回の種まきまで進めた局面です（指し方の列ごとに1行）。
  - `moves`＝指した穴の番号の列（`start` は初期盤面）、`ply`＝種まきの回数、`player_to_move`＝次に指す人（`first`＝先手、`second`＝後手）。
  - `mover_pits`・`opponent_pits`＝手番の人と相手の穴の石（各自から見て左から）、`stones_on_board`＝盤上の石。
  - `result`＝双方が最善を尽くしたときの勝者、`winning_moves`＝手番の人が勝ちを保てる穴（無ければ空）。
  - データ中の `moves`・`winning_moves` は、着手した人から見て左から1〜6の番号です。練習用サイトの盤に表示する固定の1〜14番とは区別してください。

## 作り方と確かめ方

48個以下の石のすべての局面（1,399,358,844,975局面）を後退解析で解いた表から、上の範囲を書き出しました。

- 解析器とは別に書いた検査器で、すべての局面について、勝敗がそこから指せる手の行き先の勝敗と矛盾しないことと、区画ごとの目録（局面の数・勝ちの数・SHA-256）を確かめました。不一致は0件でした。記録は GitHub のリポジトリの `verify/independent/evidence/full48/` にあります。
- 公開用の形式に変えるときは、区画ごとに、元の表の値とすべて照らし合わせています。

解析器・検査器・変換とサイトのコードは https://github.com/imaeakira/mancala-basic-solved にあります（MIT ライセンス）。同じコードで表を作り直し、区画ごとの SHA-256 の目録と照らし合わせられます。

## ファイルと読み方

- `data/manifest.json`：目録（区画ごとの局面の数・勝ちの数・ファイルの大きさ）
- `data/stats.json`：収録の数と、変換のときの照合の結果
- `data/nNN/AXX_BYY.idx`・`.dat`：盤上の石が NN 個で、手番の人の側に XX 個・相手の側に YY 個の局面の区画（索引と、圧縮した本体）
- `viewer/`：Dataset Viewer 用の小さな表（上記）
- `docs/`：ルール（`rules.md`）・局面の番号の付け方（`format.md`）・公開用の形式（`web-format.md`）

全部で約19GBです。ふだんの練習や調べ物で、全部をダウンロードする必要はありません。コミットのハッシュを固定した resolve URL から、必要な索引と圧縮した塊だけを HTTP の Range 要求で読めます（練習用サイトも、この方法で読んでいます）。

- 練習用サイト（大人向け）：https://imaeakira.github.io/mancala-basic-solved/adult.html
- 練習用サイト（子ども向け）：https://imaeakira.github.io/mancala-basic-solved/
- コード：https://github.com/imaeakira/mancala-basic-solved

## ライセンスと引用

このデータと文書は CC BY 4.0 で提供します。出典として次を示してください。

> imaeakira, マンカラ・ベーシックの完全勝敗表（6穴4石）, 2026, https://huggingface.co/datasets/imaeakira/mancala-basic-solved

# English

## Mancala Basic: complete win/loss table (6 pits × 4 stones)

This dataset gives the game-theoretic result (a win or a loss for the player to move, with perfect play by both sides) of every position that can arise in Mancala Basic started from the standard board: six pits on each side with four stones in every pit (48 stones). The rules follow "Mancala Basic" as published by the Japan Recreation Association ([PDF, Japanese](https://recreation.or.jp/WP_ORJP/wp-content/uploads/mancala_basic.pdf)); `docs/rules.md` is the normative version, including the details the leaflet leaves open. It is an independent educational and research dataset, not an official product or organization resource.

**Result.** The initial position is a first-player win. Of the 10 ways to play the first turn (counting the extra turns earned when the last stone lands in a goal), only 3→5 and 3→6 win; the other 8 lose (pits are numbered 1–6 from each player's left).

**Coverage.** All arrangements with at most 42 stones on the board (343,006,888,770 positions, reachable or not, so every position reachable from the initial position is included; 130,335,884,226 of them, 38.00%, are reachable — see [research/reach42/results](https://github.com/imaeakira/mancala-basic-solved/tree/main/research/reach42/results); this count comes from a single tool and has not been checked by a second implementation) and the positions with 43–48 stones that are reachable from the initial position (208,980,935). Values are 1 = win and 0 = loss for the player to move. Stones in the goals are not points: the first player whose six pits are all empty wins. Positions with 43–48 stones that are missing from the table are unreachable, not losses.

**Dataset Viewer.** The full table uses a custom binary format for byte-range reads, so the viewer shows two small tables derived from it (made by `web/tools/make_viewer_tables.py` in the code repository): `summary` (1,097 rows: the number of positions and the wins for the player to move, by stones on the board and by how they are split between the two sides) and `opening` (5,958 rows: every position after up to five sowings from the start, with the result and the winning pits).

**Method and verification.** The source table covers all 1,399,358,844,975 positions with at most 48 stones and was computed by retrograde analysis. An independently written checker verified, for every position, that its value is consistent with the values after every legal move, and that the per-block manifests (counts, wins and SHA-256) match, with zero mismatches. The conversion to the published format compares every value with the source table, block by block.

**Files.** `data/manifest.json` (blocks, counts and sizes), `data/stats.json` (coverage and conversion checks), `data/nNN/AXX_BYY.idx` and `.dat` (the index and the compressed pages for NN stones on the board, with XX on the mover's side and YY on the opponent's side), `viewer/` (the small tables above) and `docs/` (rules, position numbering and the published format). About 19 GB in total; use commit-pinned resolve URLs and HTTP range requests to read only the index entries and compressed pages you need.

- Code (MIT License): https://github.com/imaeakira/mancala-basic-solved
- Practice site for adults (Japanese): https://imaeakira.github.io/mancala-basic-solved/adult.html
- Practice site for children (Japanese): https://imaeakira.github.io/mancala-basic-solved/

License: CC BY 4.0 (data and documents). Please cite: imaeakira, Mancala Basic complete win/loss table (6 pits × 4 stones), 2026, https://huggingface.co/datasets/imaeakira/mancala-basic-solved
