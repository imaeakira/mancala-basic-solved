# マンカラ・ベーシックを全局面まで解く

日本レクリエーション協会の「マンカラ・ベーシック」（6つの穴×2列・各穴4個・両方のゴールに配る・先に自陣を空にした人の勝ち）について、盤上の石が48個以下の**全 1,399,358,844,975 局面**の勝敗を、後退解析で求めたプロジェクトです。

- **結果**：初期局面は、双方が最善を尽くせば**先手の勝ち**です。先手の最初の手番の指し方（続けて指す手を含めて10通り）のうち、勝てるのは **③→⑤** と **③→⑥** の2通りだけで、ほかの8通りは後手の勝ちになります（練習用サイトと同じ公式マニュアルの番号：手前の陣は左から1〜6番、右のゴールは7番、奥の陣は右から8〜13番、左のゴールは14番。ここでは先手を手前に置きます）。
- **到達可能な局面**：初期盤面から到達可能な局面は 130,544,865,161 局面で、48石以下の全局面の約9.33%です。42石以下では 130,335,884,226 局面（42石以下の全局面の38.00%）です（[`research/reach42/results/`](research/reach42/results/README.md)）。
- **練習用サイト（大人向け）**：https://imaeakira.github.io/mancala-basic-solved/adult.html
- **練習用サイト（子ども向け）**：https://imaeakira.github.io/mancala-basic-solved/
- **勝敗表（Hugging Face）**：<https://huggingface.co/datasets/imaeakira/mancala-basic-solved>（公開の表は、42石以下の全局面と、43〜48石で初期盤面から到達可能な局面です。48石以下の全局面の表は、この解析器で作り直せます）
- **解説記事（note）**：準備中

## ルール

正本は [`docs/rules.md`](docs/rules.md) です。遊び方の説明書に書かれていない細部（石が14個以上のときは元の穴にも配る、など）の決め方も書いています。

## 中身

| フォルダ | 中身 |
|---|---|
| [`solver/`](solver/) | 全局面の解析器（C++17）。結果は区画ごとの SHA-256 の目録つき |
| [`verify/independent/`](verify/independent/) | 別に書いたもう1つの解析器と、全局面の局所の整合の検査器 |
| [`research/reach/`](research/reach/) | 初期局面から到達できる局面の数え上げ（解析器とは別の実装） |
| [`research/reach42/`](research/reach42/) | 初期盤面から到達可能な局面の、48石から0石までの全層の数え上げ（2026年12月10日の結果は `results/`） |
| [`analysis/`](analysis/) | 勝敗表から攻略法を引き出す分析（初手と序盤の勝ち筋・人が使える目安の正答率・間違えやすい局面・終盤の規則） |
| [`web/`](web/) | 練習用サイトと、公開用の形への変換の道具 |
| [`docs/`](docs/) | ルール・表の形式・公開用の形式 |

## 検証

- 22石以下の全276区画で、別々に書いた2つの解析器の結果が SHA-256 まで一致しました（[`verify/independent/tests/results/04_ref_solver_n22_manifest.tsv`](verify/independent/tests/results/04_ref_solver_n22_manifest.tsv) と [`solver/evidence/full48_manifest.tsv`](solver/evidence/full48_manifest.tsv)）。
- 27石以下の全局面（約39億）で、以前の別の研究の表との不一致は0件でした（[`solver/evidence/r2/server_r1_results.txt`](solver/evidence/r2/server_r1_results.txt)）。
- 43〜48石の到達できる局面（208,980,935局面）は、別々の2つの実装で数え上げ、各層の局面数・終局の数・2種類の集約の指紋（hsum・hxor。[`docs/format.md`](docs/format.md) 追補 v1.1）が一致しました（全番号列の SHA-256 の照合とは別です）。
- 48石から0石までの到達可能な局面の数え上げ（[`research/reach42/`](research/reach42/)）：各穴1・2・3石の小さい版で全層を参照器と局面の番号まで照合し、各穴4石の43〜48石は上の2つの実装の数と区画ごとに一致しました。42石以下の数は、この道具だけの数です（別の実装での照合はしていません）。
- 全48石の表（1,225区画・1,399,358,844,975局面）：解析器とは別に書いた検査器で、すべての局面について、勝敗がそこから指せる手の行き先の勝敗と矛盾しないこと、および区画ごとの目録（局面数・勝ちの数・SHA-256）を確かめ、不一致は0件でした（2026年12月10日）。記録は [`verify/independent/evidence/full48/`](verify/independent/evidence/full48/) にあります。終局の勝敗が正しく、同じ局面に戻らない（[`docs/rules.md`](docs/rules.md)）ことと合わせると、表のすべての値がルールどおりの勝敗と一致します。

## 作り直し方

[`solver/README.md`](solver/README.md) の手順で、同じ表を作り直せます。区画ごとの SHA-256 を、公開している目録と照合できます。

## ライセンス

- このプロジェクトの独自のソースコード：MIT License（[`LICENSE`](LICENSE)）
- 独自の勝敗表のデータと文書（README などの説明を含む）：CC BY 4.0

このプロジェクトは個人の取り組みで、特定の団体・製品の公式のものではありません。開発には AI（Anthropic Claude・OpenAI ChatGPT・Google Gemini）の支援を使いました。

---

# Solving Mancala Basic for every position

This project computes, by retrograde analysis, the game-theoretic value of **all 1,399,358,844,975 positions** with at most 48 stones of "Mancala Basic" as described by the Japan Recreation Association (two rows of six pits, four stones per pit, stones are sown into both stores, and the first player to empty their own row wins).

- Result: with perfect play the initial position is a **first-player win**. Of the 10 possible first turns (counting extra moves), only ③→⑤ and ③→⑥ win; the other 8 lose (using the manual's numbering as on the practice site: near pits 1–6 from left to right, right store 7, far pits 8–13 from right to left, left store 14; the first player is shown on the near side here).
- Reachable positions: 130,544,865,161 positions (about 9.33% of all positions with at most 48 stones) are reachable from the initial position; among the positions with at most 42 stones, 130,335,884,226 (38.00%) are reachable ([`research/reach42/results/`](research/reach42/results/README.md), in Japanese).
- Practice site for adults (Japanese): https://imaeakira.github.io/mancala-basic-solved/adult.html
- Practice site for children (Japanese): https://imaeakira.github.io/mancala-basic-solved/
- Win/loss table (Hugging Face): https://huggingface.co/datasets/imaeakira/mancala-basic-solved (all positions with at most 42 stones, plus the positions with 43–48 stones that are reachable from the initial position; the full table of all positions with at most 48 stones can be regenerated with the solver)

The rules are specified in [`docs/rules.md`](docs/rules.md) (in Japanese). Verification: two independently written solvers agree bit-for-bit (SHA-256) on all 276 blocks with at most 22 stones; all positions with at most 27 stones agree with an earlier independent table; for the reachable positions with 43–48 stones, two independent implementations agree on the per-layer counts, terminal counts and two aggregate 64-bit fingerprints (hsum and hxor; not a byte-level SHA-256 comparison of the full lists); a third tool that counts the reachable positions on every layer from 48 down to 0 stones ([`research/reach42/`](research/reach42/)) matches a reference position by position on every layer of the 1-, 2- and 3-stones-per-pit variants and matches the counts above for 43–48 stones (its count for at most 42 stones has not been checked by a second implementation); and an independently written checker confirmed, for all 1,399,358,844,975 positions, that each value is consistent with the values after every legal move and that the per-block manifest matches (0 mismatches, [`verify/independent/evidence/full48/`](verify/independent/evidence/full48/)). Original project code: MIT. Original data and documents: CC BY 4.0. The independent checker links against zlib (zlib License), which is not bundled in this repository. Development was assisted by AI tools (Anthropic Claude, OpenAI ChatGPT, Google Gemini). This is an independent project and is not an official product of any organization.
