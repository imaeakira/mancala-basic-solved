# 全48石の表の独立検査（check_local）の記録

解析器（`solver/`）が作った全48石の勝敗表を、この独立検査器 `check_local` で全局面について確かめた記録です。

## 結果

```
SUMMARY	from_n=0	to_n=48	checked_blocks=1225	skipped_blocks=0	checked_positions=1399358844975	resumed_positions=0	mismatches=0	manifest_errors=0	failed_blocks=0	sec=9977.187	RESULT=PASS
```

- 0〜48石の全 1,225 区画・**1,399,358,844,975 局面**を検査し、**不一致 0 件・目録の誤り 0 件・失敗した区画 0**（`RESULT=PASS`）。
- 区画ごとの結果は [`check_0_48.log`](check_0_48.log)（1,225 行の `BLOCK` と最後の `SUMMARY`。すべて `status=PASS`）。

## 確かめた事

- 各局面の勝敗が、そこから指せるすべての手の行き先の勝敗と矛盾しないこと（連続して指せる手は同じ手番の値、手番が移る手は反転した値。終局は規則どおりの勝敗）。
- 目録（`manifest.tsv`）の各区画の局面数・勝ちの数・バイト数・SHA-256 が表のファイルと一致し、余りのビットが 0 であること。

石が減らない手では両陣の「穴番号×石数」の合計が必ず増えるので、同じ局面に戻ることはありません（[`docs/rules.md`](../../../../docs/rules.md)）。終局の勝敗が正しく、すべての局面で上の整合が成り立てば、石の少ない局面から順に、表のすべての値が `docs/rules.md` のルールでの正しい勝敗と一致します。この検査器は、ルールの正本（`docs/rules.md`）と表の形式（[`docs/format.md`](../../../../docs/format.md)）だけを根拠に、解析器とは別に書いたものです（検査器の試験は [`../../README.md`](../../README.md)）。

## 実行の条件

| 項目 | 値 |
|---|---|
| 実行 | 2026-12-09 22:11 〜 2026-12-10 00:57（日本時間）・経過 2時間46分17秒 |
| 計算機 | 16スレッドの Linux 機（WSL2）・g++ 15.2.0 |
| コマンド | `./check_local --dir <表のフォルダ> --log check_0_48.log --threads 16 --mem-gb 6 --from-n 0 --to-n 48` |
| 最大の常駐メモリ | 7,219,528 KiB（約6.9GiB） |
| 検査した表の目録の SHA-256 | `17e53c5e87118916849debffceade90f1ee9a9c93327d658abd0e1da8ec7d7d4`（[`solver/evidence/full48_manifest.tsv`](../../../../solver/evidence/full48_manifest.tsv) と同じ） |
| 検査器のソースの SHA-256 | `src/check_local.cpp` `d6a5b694fc866ab63a984e8b79ee8ff42179df480e3eebadd51607d2d56d43f6`・`src/mancala_common.hpp` `105e6375ed8e6f5dc481a580a0ac1e824b6f5980b95783be4cba03773b5dc1fc`・`Makefile` `fe4e7bc174f48bad32fe80facbd6c891dd10be1d9a370d8c6b3cb3dd2f3d2a5b`（`src/` の2つは今のこのリポジトリの物と同じ。`Makefile` は検査に使った版の値で、その後、Linux では使わない Windows の既定の置き場の1行だけを一般の形に直した。今の版は `d6829476dd7742735ff1d22437996a1e77e405a5251b01b585190511ed23211d`） |
| 記録 `check_0_48.log` の SHA-256 | `d958e81805a1fdacb986acac79d67ae63052ab4cffc22afb4fe7d9dbc76be27b` |
