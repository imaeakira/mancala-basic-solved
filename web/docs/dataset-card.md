---
pretty_name: Mancala Basic 48 — winning-position table v2
license: cc-by-4.0
language:
- ja
- en
tags:
- board-games
- game-solving
- retrograde-analysis
---

# マンカラ・ベーシックの勝敗表（v2）

教育・研究・再現可能なゲーム解析に使うための、マンカラ・ベーシックの局面ごとの勝敗表です。特定の団体・製品の公式データではありません。ルールは `docs/rules.md`、局面番号は `docs/format.md`、公開形式は `docs/web-format.md` を参照してください。

## 収録範囲

48石から始まるゲームについて、42石以下は全局面（343,006,888,770）、43〜48石は初期局面から到達可能な局面のみ（208,980,935）を収録します。勝敗値は手番の人から見た1=勝ち、0=負け。ゴールの石数は得点ではありません。上位層の到達不能な局面は収録外であり、負けという意味ではありません。実際の公開件数と容量は `v2/manifest.json`、`v2/stats.json` を参照してください。

## 結果

初期局面は、双方が最善を尽くせば**先手の勝ち**です。先手の最初の手番の指し方（続けて指す手を含めて10通り）のうち、勝てるのは ③→⑤ と ③→⑥ の2通りだけで、ほかの8通りは後手の勝ちになります（穴の番号は各自から見て左から①〜⑥）。

## 方法・検証

48石以下の全局面（1,399,358,844,975）を、局面グラフ（巡回なし）の後退解析で解いた元の表から転記しています。

- 別々に書いた2つの解析器の結果が、22石以下の全276区画で SHA-256 まで一致しました。
- 27石以下の全局面（約39億）で、以前の研究の表との不一致は0件でした。
- 43〜48石の到達できる局面は、独立の2つの実装で数え上げ、各層の局面数・終局の数・2種類の集約の指紋（hsum・hxor。`docs/format.md` 追補 v1.1）が一致しました（全番号列の SHA-256 の照合とは別です）。
- 全48石の表（1,225区画・1,399,358,844,975局面）：解析器とは別に書いた検査器で、すべての局面について、勝敗がそこから指せる手の行き先の勝敗と矛盾しないこと、および区画ごとの目録（局面数・勝ちの数・SHA-256）を確かめ、不一致は0件でした（2026年12月10日）。記録はコードのリポジトリの `verify/independent/evidence/full48/` にあります。
- 変換：密な区画は圧縮塊を全件展開して、元の表の SHA-256・勝ち数・長さと照合しました。疎な区画は、到達番号列の SHA-256 と全値を元の表と照合しました（変換の道具 `web/tools/webdata.py` の `verify_block` と `web/tools/sparse.py` の `verify_sparse` が区画ごとに照合し、1つでも違えば止まります。結果は `v2/stats.json` の `verification` の欄）。

解析器・検査器・変換とサイトのコードは https://github.com/imaeakira/mancala-basic-solved にあります（独自のコードは MIT ライセンス。同梱する第三者のコード zlib は zlib License）。同じコードで表を作り直し、区画ごとの SHA-256 の目録と照合できます。

## 使い方と注意

コミットのハッシュを固定した resolve URL で、必要な索引と圧縮塊だけをHTTP Rangeで取得してください。全ファイルの一括ダウンロードは通常の練習には不要です。形式はカスタムバイナリで、一般の表形式データセット閲覧機能の対象外です。

- 練習サイト：https://imaeakira.github.io/mancala-basic-solved/
- コード：https://github.com/imaeakira/mancala-basic-solved

## ライセンスと引用

このデータと文書は CC BY 4.0 で提供します。出典として次を示してください。

> imaeakira, マンカラ・ベーシックの勝敗表（v2）, 2026, https://huggingface.co/datasets/imaeakira/mancala-basic-solved

# English

An independent educational and research dataset for Mancala Basic under the exact rules in `docs/rules.md`. Each value represents a win (1) or loss (0) for the side to move. Dense layers cover all positions with at most 42 stones on the board; layers 43–48 cover only positions reachable from the initial position. Missing entries do not mean losses. The data are stored as indexed, independently compressed binary pages suitable for anonymous HTTP byte-range requests. See `docs/format.md` and `docs/web-format.md` for reproducibility, and `v2/stats.json` for coverage and counts. The dataset is not an official product or organization resource.

The source table covers all 1,399,358,844,975 positions with at most 48 stones and was computed by retrograde analysis. Two independently written solvers agree bit-for-bit (SHA-256) on all 276 blocks with at most 22 stones; all positions with at most 27 stones agree with an earlier independent table; for the reachable positions with 43–48 stones, two independent implementations agree on the per-layer counts, terminal counts and two aggregate 64-bit fingerprints (hsum and hxor; not a byte-level SHA-256 comparison of the full lists); and an independently written checker verified, for all 1,399,358,844,975 positions, that each value is consistent with the values after every legal move and that the per-block manifests match, with zero mismatches. Code (original code MIT; bundled zlib under the zlib License): https://github.com/imaeakira/mancala-basic-solved. Practice site: https://imaeakira.github.io/mancala-basic-solved/.

License: CC BY 4.0 (data and documents). The code in the GitHub repository is MIT-licensed, except bundled third-party software (zlib: zlib License). Please cite: imaeakira, Mancala Basic winning-position table (v2), 2026, https://huggingface.co/datasets/imaeakira/mancala-basic-solved
