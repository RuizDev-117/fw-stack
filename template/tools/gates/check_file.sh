#!/usr/bin/env bash
# Fast per-file checks (< 2 s) after an edit or before a commit.
# Built in: language-level rules. Project-specific patterns: .agents/checks.conf.
# Harness-independent. Input: file paths as arguments, or JSON on stdin with tool_input.file_path.
# Exit: 0 clean, 2 problems found (details on stderr, phrased as instructions to fix).
set -uo pipefail

if [ "$#" -gt 0 ]; then
  files=("$@")
else
  mapfile -t files < <(python3 -c 'import json,sys; d=json.load(sys.stdin); print((d.get("tool_input") or d).get("file_path",""))' 2>/dev/null)
fi
root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
conf="$root/.agents/checks.conf"

status=0
for file in "${files[@]}"; do
  case "$file" in *.c|*.h|*.cpp|*.hpp|*.cc) ;; *) continue ;; esac
  [ -f "$file" ] || continue
  problems=""
  lines_of() { grep -nE -- "$1" "$file" | grep -v 'NOLINT' | cut -d: -f1 | head -5 | tr '\n' ' '; }

  if command -v clang-format >/dev/null && [ -f "$root/.clang-format" ]; then
    clang-format --dry-run --Werror "$file" >/dev/null 2>&1 || problems+="- Format: run clang-format -i $file"$'\n'
  fi

  hits="$(lines_of '\b(malloc|calloc|realloc|free|new|delete)[[:space:]]*[(\[]')"
  [ -n "$hits" ] && problems+="- Dynamic allocation (lines $hits): forbidden after init. If it runs only at init, mark /* NOLINT(alloc): <reason> */."$'\n'

  hits="$(lines_of '\b(gets|strcpy|strcat|sprintf|vsprintf|atoi|atol)[[:space:]]*\(')"
  [ -n "$hits" ] && problems+="- Unsafe libc call (lines $hits): use bounded variants (snprintf, strtol with checks, explicit lengths)."$'\n'

  case "$file" in
    *.c|*.cpp|*.cc)
      hits="$(lines_of '^[[:space:]]*(/\*\*|///|/\*!)|[@\\](brief|param|retval|return)\b')"
      [ -n "$hits" ] && problems+="- Doxygen in implementation file (lines $hits): documentation belongs in the header only."$'\n'
      ;;
  esac

  if [ -f "$conf" ]; then
    while IFS=$'\t' read -r regex message || [ -n "$regex" ]; do
      case "$regex" in ''|\#*) continue ;; esac
      hits="$(lines_of "$regex")"
      [ -n "$hits" ] && problems+="- ${message:-pattern forbidden by .agents/checks.conf} (lines $hits)"$'\n'
    done <"$conf"
  fi

  if [ -n "$problems" ]; then
    printf 'check_file %s:\n%s' "$file" "$problems" >&2
    status=2
  fi
done
exit "$status"
