#!/usr/bin/env bash
# Verification gate. Harness-independent: called by agent hooks, git hooks and CI.
# Usage: tools/gates/gate.sh [quick|full|ci|nightly|release]
#   quick    host tests + lint                               (seconds; while iterating)
#   full     build + host tests + lint + docs + spec          (definition of done; pre-push)
#   ci       full + coverage + fuzz, without the build         (every push; the build is its own CI job)
#   nightly  fuzz + mutation                                   (long runs; raise FUZZ_SECONDS, GATE_TIMEOUT)
#   release  full + coverage + fuzz + mutation + strict spec  (before tagging a release)
# Env:  GATE_SKIP="BUILD MUTATION" skips steps (e.g. CI jobs without the SDK).
# Steps that need code skip while core/ or public headers do not exist yet; in release that is a failure.
# An empty command is a failure: skip on purpose with GATE_SKIP, never by omission. Only BUILD_CMD may be
# empty, until the SDK is known; not in release.
# Exit: 0 all steps passed, 1 a step failed, 2 configuration error.
set -uo pipefail

level="${1:-full}"
root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$root" || exit 2
[ -f .agents/fw.env ] || { echo "gate: missing .agents/fw.env" >&2; exit 2; }
# shellcheck disable=SC1091
source .agents/fw.env
: "${GATE_TIMEOUT:=900}"

case "$level" in
  quick)   steps=(HOST_TEST LINT) ;;
  full)    steps=(BUILD HOST_TEST LINT DOC SPEC) ;;
  ci)      steps=(HOST_TEST LINT DOC SPEC COVERAGE FUZZ) ;;
  nightly) steps=(FUZZ MUTATION) ;;
  release) steps=(BUILD HOST_TEST LINT DOC SPEC_STRICT COVERAGE FUZZ MUTATION) ;;
  *) echo "gate: unknown level '$level' (quick|full|ci|nightly|release)" >&2; exit 2 ;;
esac
# shellcheck disable=SC2034  # read through ${!var} below
SPEC_STRICT_CMD="${SPEC_CMD:+$SPEC_CMD --strict}"

case "$level" in ci|release) export LINT_STRICT=1 ;; esac

missing_input() {  # missing_input <step> : prints what the step lacks, or nothing
  case "$1" in
    HOST_TEST|COVERAGE|FUZZ|MUTATION)
      [ -n "$(find core -name '*.c' -o -name '*.cpp' 2>/dev/null | head -1)" ] || echo "no sources in core/" ;;
    DOC)
      git ls-files -co --exclude-standard -- '*.h' '*.hpp' | grep -qvE '^(test|tools|build|\.agents|\.claude)/' \
        || echo "no public headers" ;;
  esac
}

logdir=".agents/gate-logs"
mkdir -p "$logdir"
failed=()
printf 'gate %s\n' "$level"
for step in "${steps[@]}"; do
  if [[ " ${GATE_SKIP:-} " == *" $step "* ]]; then
    printf '  %-12s SKIP (GATE_SKIP)\n' "$step"
    continue
  fi
  var="${step}_CMD"
  cmd="${!var:-}"
  if [ -z "$cmd" ] && { [ "$level" = release ] || [ "$step" != BUILD ]; }; then
    echo "$var is empty in .agents/fw.env" >"$logdir/${step,,}.log"
    printf '  %-12s FAIL (no %s)\n' "$step" "$var"; failed+=("$step")
    continue
  elif [ -z "$cmd" ]; then
    printf '  %-12s SKIP (no %s)\n' "$step" "$var"
    continue
  fi
  log="$logdir/${step,,}.log"
  lack="$(missing_input "$step")"
  if [ -n "$lack" ]; then
    if [ "$level" = release ]; then
      echo "$lack" >"$log"; printf '  %-12s FAIL (%s)\n' "$step" "$lack"; failed+=("$step")
    else
      printf '  %-12s SKIP (%s)\n' "$step" "$lack"
    fi
    continue
  fi
  start=$SECONDS
  if timeout "$GATE_TIMEOUT" bash -c "$cmd" >"$log" 2>&1; then
    printf '  %-12s PASS (%ss)\n' "$step" "$((SECONDS - start))"
  else
    printf '  %-12s FAIL (%ss) -> %s\n' "$step" "$((SECONDS - start))" "$log"
    failed+=("$step")
  fi
done

if [ "${#failed[@]}" -gt 0 ]; then
  for step in "${failed[@]}"; do
    printf '\n--- %s (last 30 lines) ---\n' "$step"
    tail -n 30 "$logdir/${step,,}.log"
  done
  exit 1
fi
exit 0
