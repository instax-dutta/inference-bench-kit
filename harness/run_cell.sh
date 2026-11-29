#!/bin/sh
# Generic cell runner for any engine and model.
# Usage: run_cell.sh ENGINE URL MODEL EXTRA SESSION "W1 W2 W3 W4"
ENGINE="$1"
URL="$2"
MODEL="$3"
EXTRA="$4"
SESSION="${5:-${BENCH_SESSION:-./runs/$(date +%F)}}"
WORKLOADS="${6:-W1 W2 W3 W4}"
PY="$(dirname "$0")/bench.py"
for W in $WORKLOADS; do
  python3 "$PY" --engine "$ENGINE" --url "$URL" --model "$MODEL" \
    --workload "$W" --runs "${BENCH_RUNS:-3}" --out "$SESSION" \
    --extra "$EXTRA" --harness-version "${BENCH_HARNESS_VERSION:-1}"
done
