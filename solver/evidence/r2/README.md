# R2 試験の記録

- `server_r1_results.txt`：R1 の本計算の実測記録（解析用の計算機・原文のまま）。R2 の実測ではない。
- `make_test.*`：R1回帰とR2の独立BFS・停止再開など。rc=0。
- `reach48_43.*`、`reach48_43_manifest.tsv`、`reach48_43_counts.tsv`、`reach48_43_progress.json`：4スレッドの全規模実測と目録。rc=0。
- `reach16_stop.*`：16スレッドで44石まで確定後、意図的な停止75。`reach16_resume.*`：続きの43石の計算、rc=0。`full_compare.log`：4スレッドと16スレッド再開の全151区画の目録・件数一致。`reach16_manifest.tsv`、`reach16_counts.tsv`、`reach16_resume_progress.json`：最終の記録。
- `reach_verify.*`：16スレッド再開結果の全ファイルのC++検査。`independent_full_verify.*`：Python標準ライブラリによる全151区画・208,980,935件の形式、SHA、昇順、重複、範囲、件数検査。両方rc=0。
- `reach_small2_full.*`、`reach_small2_full_counts.tsv`：追加の各穴2石・全層計算（独立BFSとの比較はmake testの22石以上のみ）。
- `solve20.*`、`solve20_compare.log`：R2のsolve20とR1目録の一致。

時間は作業環境の実測で解析用の計算機のR2実測ではない。全規模の `.u64` 自体は含めない。独立集計の件数と一致したことと、別実装の全番号列のSHAが一致したことは別。後者は別実装の全番号列がなく未実施。4/16スレッドの全SHA一致は同一実装の再現性の検査。
