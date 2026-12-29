#!/usr/bin/env bash
# Static analysis of hardware-independent and platform code.
# Usage: tools/gates/lint.sh [dir...]   (default: LINT_DIRS from .agents/fw.env, else "core")
# Uses whichever of clang-tidy, cppcheck and lizard are installed; reports the ones missing.
set -uo pipefail
root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$root" || exit 2
# shellcheck disable=SC1091
[ -f .agents/fw.env ] && source .agents/fw.env

read -r -a dirs <<<"${*:-${LINT_DIRS:-core}}"
mapfile -t files < <(find "${dirs[@]}" -type f \( -name '*.c' -o -name '*.cpp' \) 2>/dev/null)
[ "${#files[@]}" -eq 0 ] && { echo "lint: no sources in ${dirs[*]}"; exit 0; }

status=0
ccdb="${LINT_COMPILE_DB:-test/host/build/host}"

if command -v clang-tidy >/dev/null; then
  if [ -f "$ccdb/compile_commands.json" ]; then
    echo "== clang-tidy (${#files[@]} files)"
    clang-tidy -p "$ccdb" --quiet "${files[@]}" 2>/dev/null || status=1
  else
    echo "lint: skip clang-tidy, no $ccdb/compile_commands.json (build the host preset first)"
  fi
else
  echo "lint: clang-tidy not installed"
fi

if command -v cppcheck >/dev/null; then
  echo "== cppcheck"
  inc=(); for d in "${dirs[@]}"; do inc+=(-I "$d"); [ -d "$d/include" ] && inc+=(-I "$d/include"); done
  cppcheck --quiet --error-exitcode=1 --inline-suppr --std=c11 \
    --enable=warning,style,performance,portability \
    --suppress=missingIncludeSystem --suppress=unusedFunction \
    "${inc[@]}" "${dirs[@]}" || status=1
else
  echo "lint: cppcheck not installed"
fi

if command -v lizard >/dev/null; then
  echo "== lizard (CCN <= ${MAX_CCN:-10}, length <= ${MAX_FN_LINES:-60}, params <= ${MAX_PARAMS:-5})"
  lizard --warnings_only -C "${MAX_CCN:-10}" -L "${MAX_FN_LINES:-60}" -a "${MAX_PARAMS:-5}" "${dirs[@]}" || status=1
else
  echo "lint: lizard not installed (pip install lizard)"
fi

exit "$status"
