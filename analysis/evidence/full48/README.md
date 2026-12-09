# 全48石の表の分析（2026-12-09・analysis_r1）

- 入力：全48石の勝敗表（目録の SHA-256 `17e53c5e87118916849debffceade90f1ee9a9c93327d658abd0e1da8ec7d7d4`・`solver/evidence/full48_manifest.tsv`）と、43〜48石の到達一覧（目録の SHA-256 `6a797fe1b244a26e442de4c4bedfe8fb4ac191f6b920ba5033565c0ec419e8a1`）。
- 実行：解析用の計算機で `mancala_analysis --readers 8`（乱数種 20261208・各模擬方策 5000対局・到達一覧の1層ごと 10000 抽出・序盤 5 着手）。1分59秒・最大常駐 113,560KiB（約111MiB）・終了0・`COMPLETE` あり。
- `summary.md` が要約（`summarize.py` で作った物）。中の各 `.tsv` の意味は `analysis/README.md`。`run.log` は実行の記録（53行目のコマンドのパスは一般の形に直した）。
- 注意（`summary.md` の6節と同じ）：目安の正答率は1着手ごとの値で、対局の勝率ではない。到達一覧を均等に抽出した値・模擬対局の条件付きの分布・全局面の集計を混ぜない。全局面の局所の整合の確認は、独立の検査器の記録に残す。
