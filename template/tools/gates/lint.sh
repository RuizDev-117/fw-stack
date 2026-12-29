#!/usr/bin/env bash
# Static analysis of hardware-independent and platform code.
# Usage: tools/gates/lint.sh [dir...]   (default: LINT_DIRS from .agents/fw.env, else "core")
# Runs check_file.sh, clang-tidy, cppcheck and lizard. A missing tool is reported; with LINT_STRICT=1
# (release gate) it is a failure. clang-tidy covers the files in the host compile database: code that
# needs SDK headers is analysed by cppcheck and lizard here, and by the firmware build's own warnings.
set -uo pipefail
root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$root" || exit 2
# shellcheck disable=SC1091
[ -f .agents/fw.env ] && source .agents/fw.env

read -r -a dirs <<<"${*:-${LINT_DIRS:-core}}"
mapfile -t files < <(find "${dirs[@]}" -type f \( -name '*.c' -o -name '*.cpp' \) 2>/dev/null)
[ "${#files[@]}" -eq 0 ] && { echo "lint: no sources in ${dirs[*]}"; exit 0; }

status=0
missing() { echo "lint: $1 not installed"; [ -n "${LINT_STRICT:-}" ] && status=1; }

echo "== check_file"
mapfile -t all < <(find "${dirs[@]}" -type f \( -name '*.c' -o -name '*.cpp' -o -name '*.cc' -o -name '*.h' -o -name '*.hpp' \) 2>/dev/null)
tools="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"$tools/check_file.sh" "${all[@]}" || status=1

ccdb="${LINT_COMPILE_DB:-test/host/build/host}"

if command -v clang-tidy >/dev/null; then
  if [ -f "$ccdb/compile_commands.json" ]; then
    mapfile -t tidy < <(python3 -c 'import json,os,sys
db = {os.path.realpath(os.path.join(e["directory"], e["file"])) for e in json.load(open(sys.argv[1]))}
print("\n".join(f for f in sys.argv[2:] if os.path.realpath(f) in db))' "$ccdb/compile_commands.json" "${files[@]}" | sed '/^$/d')
    echo "== clang-tidy (${#tidy[@]} of ${#files[@]} files; the rest need SDK headers)"
    [ "${#tidy[@]}" -eq 0 ] || clang-tidy -p "$ccdb" --quiet "${tidy[@]}" 2>/dev/null || status=1
  else
    echo "lint: skip clang-tidy, no $ccdb/compile_commands.json (build the host preset first)"
  fi
else
  missing clang-tidy
fi

if command -v cppcheck >/dev/null; then
  echo "== cppcheck"
  inc=(); for d in "${dirs[@]}"; do inc+=(-I "$d"); [ -d "$d/include" ] && inc+=(-I "$d/include"); done
  cppcheck --quiet --error-exitcode=1 --inline-suppr --std=c11 \
    --enable=warning,style,performance,portability \
    --suppress=missingIncludeSystem --suppress=unusedFunction \
    "${inc[@]}" "${dirs[@]}" || status=1
else
  missing cppcheck
fi

if command -v lizard >/dev/null; then
  echo "== lizard (CCN <= ${MAX_CCN:-10}, length <= ${MAX_FN_LINES:-60}, params <= ${MAX_PARAMS:-5})"
  lizard --warnings_only -C "${MAX_CCN:-10}" -L "${MAX_FN_LINES:-60}" -a "${MAX_PARAMS:-5}" "${dirs[@]}" || status=1
else
  missing "lizard (pip install lizard)"
fi

exit "$status"
