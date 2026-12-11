---
pretty_name: マンカラ・ベーシックの完全勝敗表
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

# マンカラ・ベーシックの完全勝敗表

英語の説明は、このページの下にあります（English description is [below](#english)）。

マンカラ・ベーシックで、初期盤面から現れ得るすべての局面を含む、343,215,869,705 局面の勝敗を収めた表です。双方が最善を尽くしたときに、手番の人が勝つか負けるかが分かります。教育・研究・再現できるゲームの解析のために公開しています。

- 練習用サイト（大人向け）：https://imaeakira.github.io/mancala-basic-solved/adult.html
- 練習用サイト（子ども向け）：https://imaeakira.github.io/mancala-basic-solved/
- 勝敗表（Hugging Face）：https://huggingface.co/datasets/imaeakira/mancala-basic-solved
- コード（GitHub）：https://github.com/imaeakira/mancala-basic-solved
- 解説記事（note）：https://note.com/imaeakira/n/nf817f04faa73

## ルール

ルールは、公益財団法人 日本レクリエーション協会の「マンカラ・ベーシック」の遊び方（[PDF](https://recreation.or.jp/WP_ORJP/wp-content/uploads/mancala_basic.pdf)）に基づきます。片側に6つの穴が並び、どの穴にも石が4個ずつ（計48個）入った盤から始めます。石は両方のゴールにも配り、自分の側の6つの穴を先に空にした人の勝ちです（ゴールの石は得点ではありません）。

ルールの正本は GitHub のリポジトリの `docs/rules.md` で、このデータセットにはその写し（[`docs/rules.md`](https://huggingface.co/datasets/imaeakira/mancala-basic-solved/blob/main/docs/rules.md)）を同梱しています。説明書に書かれていない細部（石が14個以上のときは元の穴も飛ばさずに配り、14個目・28個目…が元の穴に入る、など）の決め方も書いています。

## 結果

初期盤面は、双方が最善を尽くせば**先手の勝ち**です。先手の最初の手番の手の選び方（最後の石がゴールに入ってもう一度自分の番になる手を含めて10通り）のうち、勝てるのは **③→⑤** と **③→⑥** の2通りだけで、ほかの8通りは後手の勝ちになります（練習用サイトと同じ公式マニュアルの番号：手前の陣は左から1〜6番、右のゴールは7番、奥の陣は右から8〜13番、左のゴールは14番。ここでは先手を手前に置きます）。

## 収録範囲と、到達可能な局面

盤上の石の数は、ゴールの石を除いた、12の穴にある石の合計です（ゴールに入った石は盤から除かれます）。

| 盤上の石の数 | このデータセットに収めた局面 |
|---|---|
| 42石以下 | すべての並び（343,006,888,770局面）。到達できない並びも含むので、盤を自由に置いた局面の勝敗も分かります |
| 43〜48石 | 初期盤面から到達可能な局面だけ（208,980,935局面）。表に無い局面は到達できない局面です（表に無い事は、負けという意味ではありません） |

48石以下のすべての局面（1,399,358,844,975局面）の表は、GitHub のリポジトリのコードで作り直せます（下の「作り直し方」）。

初期盤面から到達可能な局面は 130,544,865,161局面で、48石以下の全局面の約9.33%です。42石以下では 130,335,884,226局面（42石以下の全局面の38.00%）で、到達可能な局面はすべてこの表に入っています。石の数ごとの数は GitHub のリポジトリの [`research/reach42/results/layers.tsv`](https://github.com/imaeakira/mancala-basic-solved/blob/main/research/reach42/results/layers.tsv)、数え方は [`research/reach42/results/README.md`](https://github.com/imaeakira/mancala-basic-solved/blob/main/research/reach42/results/README.md) にあります。42石以下の到達可能な数は1つの道具だけの数で、別の実装での照合はしていません（43〜48石の数は、別々の2つの実装で一致しています）。

勝敗の値は、手番の人から見て 1＝勝ち、0＝負けです。

## Dataset Viewer で見られる表

表の本体は、必要な部分だけを読むための独自の形式（下の「ファイルと読み方」）なので、Dataset Viewer では本体から作った次の2つの小さな表を見られます（作る道具は GitHub のリポジトリの [`web/tools/make_viewer_tables.py`](https://github.com/imaeakira/mancala-basic-solved/blob/main/web/tools/make_viewer_tables.py)）。

- `summary`（1,097行）：盤上の石の数と、両側の石の分かれ方ごとの、収録した局面の数と手番の人の勝ちの数です。
  - `stones_on_board`＝盤上の石、`mover_side_stones`＝手番の人の側の石、`opponent_side_stones`＝相手の側の石、`positions`＝収録した局面の数、`mover_wins`＝手番の人の勝ちの数、`mover_win_rate`＝その割合。
  - `coverage` は、`all arrangements`＝すべての並び、`reachable from the initial position`＝初期盤面から到達可能な局面だけ、です。
- `opening`（5,958行）：初期盤面から、すべての手の選び方で5回の種まきまで進めた局面です（手の列ごとに1行）。
  - `moves`＝選んだ穴の番号の列（`start` は初期盤面）、`ply`＝種まきの回数、`player_to_move`＝次に手を選ぶ人（`first`＝先手、`second`＝後手）。
  - `mover_pits`・`opponent_pits`＝手番の人と相手の穴の石（各自から見て左から）、`stones_on_board`＝盤上の石。
  - `result`＝双方が最善を尽くしたときの勝者、`winning_moves`＝手番の人が勝ちを保てる穴（無ければ空）。
  - データ中の穴の番号は、手を選ぶ人から見て左から1〜6です（`moves` はそれぞれの手を選んだ人、`winning_moves` はその行の手番の人から見た番号）。練習用サイトの盤に表示する固定の1〜14番とは区別してください。

## ファイルと読み方

- `data/manifest.json`：目録（区画ごとの、全局面の数と勝ちの数 `positions`・`wins`、収録した局面の数と勝ちの数 `count`・`published_wins`、ファイルの大きさ）
- `data/stats.json`：収録の数（石の数ごと）・初期盤面と各初手の勝敗・変換のときの照合の方法
- `data/nNN/AXX_BYY.idx`・`.dat`：盤上の石が NN 個で、手番の人の側に XX 個・相手の側に YY 個の局面の区画（索引と、圧縮した本体）
- `viewer/`：Dataset Viewer 用の小さな表（上記）
- `docs/`：ルール（`rules.md`）・局面の番号の付け方（`format.md`）・公開用の形式（`web-format.md`）

全部で約19GBです。ふだんの練習や研究で、全部をダウンロードする必要はありません。コミットのハッシュを固定した resolve URL から、必要な索引と圧縮した塊だけを HTTP の Range 要求で読めます（練習用サイトも、同梱していない部分はこの方法で読んでいます）。

## 検証

ここに挙げる記録と道具は GitHub のリポジトリにあり、リンクも GitHub を指します。ルールと形式の文書（`docs/`）へのリンクは、このデータセットにある写しを指します。

- 表のすべての局面（48石以下の 1,399,358,844,975局面）を、解析器とは別に書いた検査器で確かめ、誤りは0件でした。終局ではルールで決まる勝敗、それ以外の局面では「勝ちを保てる手が1つでもあれば勝ち、1つも無ければ負け」になっていることを確かめています。局面は同じ形に戻らない（[`docs/rules.md`](https://huggingface.co/datasets/imaeakira/mancala-basic-solved/blob/main/docs/rules.md)）ので、これで表のすべての値がルールどおりの勝敗だと言えます（[記録](https://github.com/imaeakira/mancala-basic-solved/tree/main/verify/independent/evidence/full48)）。
- 22石以下の全局面では、別々に書いた2つの解析器の結果が一致しました（[記録](https://github.com/imaeakira/mancala-basic-solved/blob/main/verify/independent/tests/results/04_ref_solver_n22_manifest.tsv)）。27石以下の全局面（約39億）では、作者がこの解析の前に別のプログラムで作った表とも一致しました（[記録](https://github.com/imaeakira/mancala-basic-solved/blob/main/solver/evidence/r2/server_r1_results.txt)）。
- 到達可能な局面の数は、43〜48石では別々に書いた道具の値が一致しました。42石以下は1つの道具で数えた値です（[記録](https://github.com/imaeakira/mancala-basic-solved/tree/main/research/reach42/results)）。
- このデータセットの形式に変えた表は、元の表と照らし合わせて一致を確かめています（方法は [`docs/web-format.md`](https://huggingface.co/datasets/imaeakira/mancala-basic-solved/blob/main/docs/web-format.md)）。

## 作り直し方

GitHub のリポジトリの [`solver/README.md`](https://github.com/imaeakira/mancala-basic-solved/blob/main/solver/README.md) の手順で、48石以下の全局面の表を作り直せます。区画ごとの SHA-256 を、目録（[`solver/evidence/full48_manifest.tsv`](https://github.com/imaeakira/mancala-basic-solved/blob/main/solver/evidence/full48_manifest.tsv)）と照らし合わせられます。このデータセットの形式への変換は [`web/tools/to_web.py`](https://github.com/imaeakira/mancala-basic-solved/blob/main/web/tools/to_web.py) でします（使い方は [`web/README.md`](https://github.com/imaeakira/mancala-basic-solved/blob/main/web/README.md)）。

## ライセンスと引用

- このデータセットの勝敗表のデータと文書（この説明を含む）：CC BY 4.0
- 解析器・検査器・変換のコード（GitHub のリポジトリ）：MIT License（[`LICENSE`](https://github.com/imaeakira/mancala-basic-solved/blob/main/LICENSE)）
- 練習用サイト（GitHub のリポジトリの `web/site/`）：作者の許諾なく、複製・改変・配布をすることはできません（[`LICENSE-SITE`](https://github.com/imaeakira/mancala-basic-solved/blob/main/LICENSE-SITE)）。サイトで遊ぶのは自由で、無料です。

勝敗表を使うときは、出典として次を示してください。

> imaeakira, マンカラ・ベーシックの完全勝敗表, 2026, https://huggingface.co/datasets/imaeakira/mancala-basic-solved

このプロジェクトは個人の取り組みで、特定の団体・製品の公式のものではありません。開発には AI（Anthropic Claude・OpenAI ChatGPT・Google Gemini）の支援を使いました。

# English

## Mancala Basic: complete win/loss table

This dataset gives the game-theoretic result (a win or a loss for the player to move, with perfect play by both sides) of 343,215,869,705 positions of Mancala Basic, including every position that can arise from the standard starting board. It is published for education, research and reproducible game analysis.

- Practice site for adults (Japanese): https://imaeakira.github.io/mancala-basic-solved/adult.html
- Practice site for children (Japanese): https://imaeakira.github.io/mancala-basic-solved/
- Win/loss table (Hugging Face): https://huggingface.co/datasets/imaeakira/mancala-basic-solved
- Code (GitHub): https://github.com/imaeakira/mancala-basic-solved
- Article (note, Japanese): https://note.com/imaeakira/n/nf817f04faa73

### Rules

The rules follow "Mancala Basic" as published by the National Recreation Association of Japan ([PDF, Japanese](https://recreation.or.jp/WP_ORJP/wp-content/uploads/mancala_basic.pdf)). The board has six pits on each side, with four stones in every pit (48 stones) at the start. Stones are sown into both goals as well, and the first player whose six pits are all empty wins (stones in the goals are not points).

The normative rules are `docs/rules.md` (in Japanese) in the GitHub repository, and this dataset includes a copy ([`docs/rules.md`](https://huggingface.co/datasets/imaeakira/mancala-basic-solved/blob/main/docs/rules.md)). They include the details the leaflet leaves open (for example, the starting pit is not skipped when 14 or more stones are sown: it receives the 14th stone, the 28th, and so on).

### Result

With perfect play, the initial position is a **first-player win**. Of the 10 ways to play the first turn (each counted through any extra moves made when the last stone lands in a goal), only **③→⑤** and **③→⑥** win; the other 8 lose (numbering as in the official manual and on the practice site: near pits 1–6 from left to right, right goal 7, far pits 8–13 from right to left, left goal 14; the first player is on the near side here).

### Coverage and reachable positions

The number of stones counts only the stones in the twelve pits (a stone that enters a goal leaves the board).

| Stones on the board | Positions in this dataset |
|---|---|
| at most 42 | All arrangements (343,006,888,770 positions), reachable or not, so positions set up freely are covered too |
| 43–48 | Only the positions reachable from the initial position (208,980,935 positions); a position missing from the table is unreachable (its absence does not mean a loss) |

The full table of all 1,399,358,844,975 positions with at most 48 stones can be regenerated with the code in the GitHub repository (see "Regenerating the table").

130,544,865,161 positions, about 9.33% of all positions with at most 48 stones, are reachable from the initial position. Among the positions with at most 42 stones, 130,335,884,226 (38.00%) are reachable, and all of them are in this dataset. Counts by number of stones are in [`research/reach42/results/layers.tsv`](https://github.com/imaeakira/mancala-basic-solved/blob/main/research/reach42/results/layers.tsv) in the GitHub repository, and the method is described in [`research/reach42/results/README.md`](https://github.com/imaeakira/mancala-basic-solved/blob/main/research/reach42/results/README.md) (in Japanese). The count for at most 42 stones comes from a single tool and has not been checked by a second implementation (the counts for 43–48 stones agree between two independent implementations).

Values are 1 = win and 0 = loss for the player to move.

### Dataset Viewer

The published table uses a custom binary format for byte-range reads, so the viewer shows two small tables derived from it (made by [`web/tools/make_viewer_tables.py`](https://github.com/imaeakira/mancala-basic-solved/blob/main/web/tools/make_viewer_tables.py) in the GitHub repository): `summary` (1,097 rows: the number of positions and the wins for the player to move, by stones on the board and by how they are split between the two sides) and `opening` (5,958 rows: one row per sequence of up to five sowings from the start, including the starting position; `result` is the winner under perfect play, and `winning_moves` lists the pits with which the player to move keeps the win, empty if there are none). In the data, pits are numbered 1–6 from the left of the player concerned (in `moves`, the player who made each move; in `winning_moves`, the row's player to move), not with the fixed 1–14 numbering shown on the practice site's board.

### Files

`data/manifest.json` (per block: all positions and wins as `positions` and `wins`, the published positions and wins as `count` and `published_wins`, and file sizes), `data/stats.json` (coverage by number of stones, the values of the initial position and its moves, and a description of the conversion checks), `data/nNN/AXX_BYY.idx` and `.dat` (the index and the compressed pages for NN stones on the board, with XX on the mover's side and YY on the opponent's side), `viewer/` (the small tables above) and `docs/` (rules, position numbering and the published format). About 19 GB in total; use commit-pinned resolve URLs and HTTP range requests to read only the index entries and compressed pages you need (the practice site reads the parts it does not bundle this way).

### Verification

The records and tools listed here are in the GitHub repository, and their links go to GitHub; the links to the rules and format documents (`docs/`) go to the copies in this dataset.

- An independently written checker examined every position in the table (all 1,399,358,844,975 positions with at most 48 stones) and found no errors: every terminal position has the value the rules assign, and every other position is a win if at least one legal move keeps the win, and a loss if none does. Since a position never repeats ([`docs/rules.md`](https://huggingface.co/datasets/imaeakira/mancala-basic-solved/blob/main/docs/rules.md)), this shows that every value in the table is the game-theoretic value under the rules ([records](https://github.com/imaeakira/mancala-basic-solved/tree/main/verify/independent/evidence/full48)).
- For all positions with at most 22 stones, two independently written solvers agree ([record](https://github.com/imaeakira/mancala-basic-solved/blob/main/verify/independent/tests/results/04_ref_solver_n22_manifest.tsv)). For all positions with at most 27 stones (about 3.9 billion), the table also agrees with a table the author had built earlier with a different program ([record](https://github.com/imaeakira/mancala-basic-solved/blob/main/solver/evidence/r2/server_r1_results.txt)).
- The reachable counts for 43–48 stones agree between independently written tools; the count for at most 42 stones comes from a single tool ([records](https://github.com/imaeakira/mancala-basic-solved/tree/main/research/reach42/results)).
- The table converted to the format of this dataset was checked against the source table (method: [`docs/web-format.md`](https://huggingface.co/datasets/imaeakira/mancala-basic-solved/blob/main/docs/web-format.md)).

### Regenerating the table

The full table can be regenerated by following [`solver/README.md`](https://github.com/imaeakira/mancala-basic-solved/blob/main/solver/README.md) in the GitHub repository, and the per-block SHA-256 values can be compared with the manifest ([`solver/evidence/full48_manifest.tsv`](https://github.com/imaeakira/mancala-basic-solved/blob/main/solver/evidence/full48_manifest.tsv)). The conversion to the format of this dataset is done by [`web/tools/to_web.py`](https://github.com/imaeakira/mancala-basic-solved/blob/main/web/tools/to_web.py) (usage in [`web/README.md`](https://github.com/imaeakira/mancala-basic-solved/blob/main/web/README.md), in Japanese).

### License and citation

- Win/loss data and documents in this dataset (including this card): CC BY 4.0
- Code for the solvers, checkers and conversion (GitHub repository): MIT License ([`LICENSE`](https://github.com/imaeakira/mancala-basic-solved/blob/main/LICENSE))
- The practice sites (`web/site/` in the GitHub repository): you may not copy, modify or distribute them without the author's permission ([`LICENSE-SITE`](https://github.com/imaeakira/mancala-basic-solved/blob/main/LICENSE-SITE)). Anyone may play on the published sites free of charge.

When you use the table, please cite:

> imaeakira, Mancala Basic: complete win/loss table, 2026, https://huggingface.co/datasets/imaeakira/mancala-basic-solved

This is an independent personal project and is not an official product of any organization. Development was assisted by AI tools (Anthropic Claude, OpenAI ChatGPT, Google Gemini).
