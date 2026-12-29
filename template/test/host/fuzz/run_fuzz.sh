#!/usr/bin/env bash
# Builds and runs every fuzz target for a fixed time. Crashes are saved as crash-* files
# in the target's corpus directory; reproduce with: build/fuzz/<target> <crash-file>
# Usage (from test/host): fuzz/run_fuzz.sh [seconds-per-target]
set -euo pipefail
cd "$(dirname "$0")/.."

seconds="${1:-60}"
cmake --preset fuzz >/dev/null
cmake --build --preset fuzz

status=0
for bin in build/fuzz/fuzz_*; do
  [ -x "$bin" ] || continue
  name="$(basename "$bin")"
  corpus="fuzz/corpus/$name"
  mkdir -p "$corpus"
  echo "== $name (${seconds}s)"
  if ! "$bin" "$corpus" -max_total_time="$seconds" -artifact_prefix="$corpus/" -print_final_stats=1; then
    echo "FAIL: $name found a crash; see $corpus/crash-*" >&2
    status=1
  fi
done
exit "$status"
