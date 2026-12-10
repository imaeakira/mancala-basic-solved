#!/bin/bash
# 初期盤面から到達可能な局面を、48石から0石まで全部の層で数える（research/reach42）。
# 使い方: bash run_all.sh <公開の勝敗表の data フォルダー> <作業フォルダー> <出力フォルダー>
#   スレッド数・メモリ・ディスクの上限は、環境変数 THREADS（既定 16）・MEMORY_MIB（既定 7000）・DISK_LIMIT_GB（既定 60）で変えられる。
# 段：コンパイルと基本試験 → 43〜48石の公開の目録との照合 → 各穴1・2・3石の全層照合 → 本番の全層計算（48石から0石まで）。
# 段ごとに START と END（rc）を出す。どこかで落ちたら、そこで止まる（rc は落ちた段の rc）。本番は止まっても同じコマンドで続きから。
# 2026年12月10日の実行の記録と結果は results/。
set -o pipefail
DATA="$1"; WORK="$2"; OUT="$3"
if [ -z "$DATA" ] || [ -z "$WORK" ] || [ -z "$OUT" ]; then
  echo "使い方: bash run_all.sh <公開の勝敗表の data フォルダー> <作業フォルダー> <出力フォルダー>" >&2
  exit 64
fi
THREADS="${THREADS:-16}"; MEM="${MEMORY_MIB:-7000}"; DISK="${DISK_LIMIT_GB:-60}"
cd "$(dirname "$0")" || exit 2
mkdir -p "$WORK"
step() {
  local name="$1"; shift
  echo "[$(date '+%F %T')] START $name"
  "$@"
  local rc=$?
  echo "[$(date '+%F %T')] END $name rc=$rc"
  return $rc
}
step build make -j4 || exit $?
step test make test || exit $?
step test-high make test-high ARGS="--web-data $DATA --threads $THREADS --memory-mib $MEM --work-parent $WORK" || exit $?
step test-full make test-full ARGS="--threads $THREADS --memory-mib $MEM --work-parent $WORK" || exit $?
step run python3 run.py --out "$OUT" --web-data "$DATA" --threads "$THREADS" --memory-mib "$MEM" --disk-limit-gb "$DISK" || exit $?
echo "[$(date '+%F %T')] ALL_DONE"
