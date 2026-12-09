#!/usr/bin/env sh
set -eu

SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ROOT_DIR="$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

EXE=""
if [ -f "./ref_solver.exe" ]; then
    EXE=".exe"
fi

mkdir -p tests/results
rm -f tests/results/01_format_examples.log

echo "=== [1/2] Running format.md examples & unit tests ==="
"./test_format_examples${EXE}" --out tests/results/01_format_examples.log

echo "=== [2/2] Running integration, resume, LRU & mutation tests ==="
"./test_integration${EXE}" --bin-dir . --out tests/results/02_integration_and_mutations.log

echo "=== ALL TESTS PASSED ==="
