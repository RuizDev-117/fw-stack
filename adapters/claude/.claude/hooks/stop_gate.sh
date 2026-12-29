#!/usr/bin/env bash
# Claude Code Stop hook: the agent cannot finish while the quick gate fails, committed or not.
# The gate runs unless these exact files already passed it.
# exit 2 = keep working with the failure in context; second consecutive failure = tell the user (exit 1).
set -uo pipefail
input="$(cat)"
active="$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("stop_hook_active", False))' 2>/dev/null)"
cd "$CLAUDE_PROJECT_DIR" || exit 0

fingerprint() {  # content of everything the quick gate depends on
  git ls-files -z -co --exclude-standard -- '*.c' '*.h' '*.cpp' '*.hpp' '*.cc' '*CMakeLists.txt' '*.cmake' '*CMakePresets.json' \
    .agents/fw.env .agents/checks.conf .clang-tidy .clang-format tools/gates \
    | sort -zu | xargs -0r sha256sum 2>&1 | sha256sum
}
passed=".agents/gate-logs/stop-passed"
state="$(fingerprint)"
[ "$state" = "$(cat "$passed" 2>/dev/null)" ] && exit 0

if out="$(tools/gates/gate.sh quick 2>&1)"; then
  mkdir -p "$(dirname "$passed")" && printf '%s\n' "$state" >"$passed"
  exit 0
fi
printf 'Quick gate failed. Do not report the task as done.\n%s\n' "$out" >&2
[ "$active" = "True" ] && { echo "Gate still failing after a retry; human review needed." >&2; exit 1; }
exit 2
