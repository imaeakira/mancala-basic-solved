# マンカラ・ベーシック 独立検査器（`check_local`）と参照解析器（`ref_solver`）

`docs/rules.md`（ルールの正本）および `docs/format.md`（結果ファイルの正本・v1）のみを根拠として、本体解析器とは独立に実装した参照用解析器と全件検査器です。

## 構成

- `src/mancala_common.hpp` : 共通ヘッダ（順位 `r_m(x)`・14箇所リングの種まき着手・LSB先ビット列・FIPS 180-4 SHA-256・RFC 1950 zlib ストリーミング入出力・`manifest.tsv` 入出力）
- `src/ref_solver.cpp` : 小さい石数上限 `N` までの全区画を層の昇順・メモ化再帰で素直に確定し書き出す参照解析器
- `src/check_local.cpp` : 表フォルダ（`.bits` または `.bits.z` と `manifest.tsv`）を読み、全局面の勝敗遷移整合性および目録（`positions`・`wins`・`bytes`・`sha256`・余りビット0）を確かめる独立検査器
- `tests/test_format_examples.cpp` : `docs/format.md` の「例」の全項目・順位恒等式・SHA-256・zlib・高速行遷移式の等価性試験
- `tests/test_integration.cpp` : `ref_solver` と `check_local` の照合試験・層分割＆中断再開試験・LRU＆マルチパス省メモリ試験・変異試験（1ビット反転・区画入れ替え・目録 `sha256` 改変・余りビット非ゼロ）
- `tests/results/` : 各試験の出力ログおよび `N=20`, `N=22` の全区画所要時間・目録データ

---

## ビルドのしかた

要件：C++17 対応コンパイラ（GCC / Clang）と zlib。

### Linux（本番環境・標準 g++ と標準 zlib を使う場合）

`Makefile` を使う場合（自動でシステムの `g++` と `-lz` を使います）：

```bash
cd verify/independent
make -j4
```

`make` を使わず直接 `g++` でビルドする場合：

```bash
cd verify/independent
g++ -std=c++17 -O3 -Wall -Wextra -pthread src/ref_solver.cpp -lz -o ref_solver
g++ -std=c++17 -O3 -Wall -Wextra -pthread src/check_local.cpp -lz -o check_local
g++ -std=c++17 -O3 -Wall -Wextra -pthread tests/test_format_examples.cpp -lz -o test_format_examples
g++ -std=c++17 -O3 -Wall -Wextra -pthread tests/test_integration.cpp -lz -o test_integration
```

### Windows（w64devkit を使う場合）

w64devkit には zlib が入っていないので、zlib を別に用意し、ヘッダーとライブラリの場所を `ZLIB_CFLAGS` と `ZLIB_LDFLAGS` で渡して、静的にリンクしてビルドします：

```powershell
<w64devkit>\bin\make.exe W64BIN=<w64devkit>/bin ZLIB_CFLAGS=-I<zlib>/include ZLIB_LDFLAGS=-L<zlib>/lib -j4 -C <repo>\verify\independent all
```

（`w64devkit` が別のパスにある場合は `W64BIN=C:/path/to/w64devkit/bin` を付けてください。）

---

## 使い方

### 1. 参照解析器 `ref_solver`

石の数の上限 `N` 以下の全区画を計算し、`blocks/nXX/AXX_BXX.bits`（`--compress` 指定時は `.bits.z`）と `manifest.tsv` を出力します。

```bash
./ref_solver --max-n 16 --out ./out_n16 --threads 4
```

主なオプション：
- `--max-n <N>`（または `-n <N>`） : 石の数の上限 `N`（必須）
- `--out <dir>`（または `-o <dir>`） : 出力先フォルダ（必須）
- `--threads <T>`（または `-t <T>`） : 同一層内の独立ペア並列スレッド数（既定値 `1`）
- `--compress`（または `-z`） : `.bits` の代わりに RFC 1950 zlib 圧縮の `.bits.z` で書き出す
- `--timing-tsv <file>` : 区画ごとの `positions`, `wins`, `bytes`, `sec` を1行ずつ追記する TSV ファイル

### 2. 独立検査器 `check_local`

表フォルダ（`.bits` または `.bits.z`、および `manifest.tsv`）を検査します。

```bash
# 本番構成の例（メモリ上限 20GB・16スレッド・層 41〜48 を検査・進捗を check_41_48.log に記録）
./check_local --dir /path/to/table --log check_41_48.log --threads 16 --mem-gb 20 --from-n 41 --to-n 48
```

主なオプション：
- `--dir <dir>`（または `-d <dir>`） : 表のフォルダ（`manifest.tsv` と `blocks/` がある場所）
- `--log <file>`（または `-l <file>`） : 区画ごとの結果を1行ずつ追記するログファイル（既定値 `check_local.log`）
- `--threads <T>`（または `-t <T>`） : 検査スレッド数（既定値 `4`）
- `--mem-gb <GB>`（または `--max-mem-gb <GB>`） : メモリ上限（GB、浮動小数点可、既定値 `4.0`）
- `--from-n <N0>` : 検査開始層 `n`（既定値 `0`）
- `--to-n <N1>` : 検査終了層 `n`（既定値：`manifest.tsv` 内の最大 `n`）
- `--max-errors <K>` : 区画あたり記録する不一致局面の最大件数（既定値 `5`）
- `--no-resume` : 既存ログの完了区画スキップを行わず最初から検査し直す

#### メモリ管理・再開の動作
- 区画 `(A, B)` を検査する際、その区画と1手で到達しうる行き先区画のみを LRU キャッシュ上に保持し、隣の区画 `(A+1, B-1)` と共通する行き先区画をメモリ上で使い回します。
- `n=47..48, A=28..36` 付近（ピークは `(30,18)` の全22区画・約 22.02 GB）のように1区画＋全行き先区画の非圧縮合計がメモリ予算（`--mem-gb 20` のキャッシュ予算約 18.4 GB）を超える区画では、自動的に行き先区画を複数バッチ（20 GB 指定時は 2 バッチ）に分割して期待勝敗ビット列を蓄積するマルチパスモードに切り替わり、メモリの予算（`--mem-gb`）の中で検査します。`--mem-gb` は検査のメモリ管理に使う予算で、プロセス全体の最大常駐メモリの厳密な上限ではありません（全48石の本番では `--mem-gb 6` で最大常駐 7,219,528KiB・約6.9GiB）。
- 各区画が終わるごとに `BLOCK\tn=...\tA=...\tB=...\tstatus=PASS`（または `FAIL`）をログファイルへ即座にフラッシュします。途中で停止して同じ `--log` で再実行すると、すでに `status=PASS` で記録された区画を自動的に飛ばして続きから再開します。
- 全対象区画の検査後、末尾に `SUMMARY\t...\tRESULT=PASS`（終了コード `0`）または `RESULT=FAIL`（終了コード `1`）を出力します。

---

## 試験の実行と結果

全自動試験（単体試験＋統合・再開・省メモリ・変異試験）は次のコマンドで実行できます：

```bash
make test
# または
sh tests/run_tests.sh
```

### 手元環境での試験結果一覧（4スレッド・メモリ 4GB 以内）

1. **`docs/format.md` の例および共通基盤の単体試験**（`tests/results/01_format_examples.log`）：**28 / 28 PASS**
   - `format.md` の順位表 8 例、`N6(24) = 118,755`、全区画数 `1,225`、全局面数 `1,399,358,844,975`、初期局面の番号 `8,546,869,320`
   - 初期局面からの着手 ①〜⑥ の連続着手有無・着手後局面・区画・番号の全件一致
   - 周回例（穴③から13個・穴⑥から20個でゴール計3個・穴③から14個で元の穴への配分）の全件一致
   - `m = 0..24` の全 `593,775` 組に対する定義式 `rank6_spec`・高速式 `rank6_fast`・辞書順番号の全件一致
   - `n <= 8` の全 `292,032` 遷移に対する `check_local` 行事前計算遷移と `apply_move_spec` の全件一致
   - SHA-256 標準テストベクタ 3 件、zlib（`.bits.z`）圧縮解凍と末尾ゴミ検出

2. **統合・再開・省メモリ・変異試験**（`tests/results/02_integration_and_mutations.log`）：**13 / 13 PASS**
   - `ref_solver` `N=10` の 1 スレッド `.bits` 出力と 4 スレッド `.bits.z` 出力の `manifest.tsv` 完全一致
   - `ref_solver` `N=16`（153区画・`30,421,755` 局面・勝ち `16,037,873`）に対する `check_local` 全件検証 PASS（0.41秒）
   - `.bits.z` での `--from-n`/`--to-n` 分割実行と、末尾不完全行を含む中断ログからの再開（66区画スキップ＋87区画検査）PASS
   - 極小 `--mem-gb` 指定による LRU 解放およびマルチパス検査モードの正常表 PASS
   - **変異試験（すべて確実に `RESULT=FAIL` となり原因・反転局面を報告）**：
     - `.bits` 一般区画 `(5,5)` の 1 ビット反転 → FAIL & 反転局面 `(0,1,1,1,1,1, 1,1,0,1,1,1)` 報告
     - 1 ビット反転＋目録 `wins`/`sha256` 偽造（1パスおよびマルチパス） → ルール遷移検査により FAIL & 反転局面 `(2,0,1,0,2,0, 0,2,0,1,0,2)` 報告
     - `.bits.z` 圧縮区画 `(4,6)` の 1 ビット反転 → FAIL & 反転局面 `(1,0,2,0,1,0, 1,1,1,1,1,1)` 報告
     - 基底区画 `(0,6)` および `(6,0)` の 1 ビット反転 → FAIL & 反転局面報告
     - 区画ファイルの入れ替え（同サイズ `(4,6)`↔`(6,4)` および異サイズ `(3,7)`↔`(5,5)`） → FAIL
     - `manifest.tsv` の `sha256` を 1 文字変更 → FAIL（`Manifest sha256 mismatch`）
     - 最終バイトの余りビット非ゼロ → FAIL（`Non-zero unused padding bits`）

3. **上限試験（`N = 20` および `N = 22`、4スレッド）**
   - `N = 20`（`tests/results/03_*`）：全 **231 区画**・**`225,792,840` 局面**・総勝ち数 **`117,054,035`**
     - `ref_solver` 所要時間：**31.609 秒**、`check_local`（`.bits.z` 全件検査）：**2.796 秒（PASS）**
   - `N = 22`（`tests/results/04_*`）：全 **276 区画**・**`548,354,040` 局面**・総勝ち数 **`285,133,059`**
     - `ref_solver` 所要時間：**85.532 秒**、`check_local`（`.bits.z` 全件検査）：**5.817 秒（PASS）**
   - 区画ごとの所要時間・勝ち数・SHA-256 は `tests/results/04_ref_solver_n22_timing.tsv` および `04_ref_solver_n22_manifest.tsv` に全件記録しています。
