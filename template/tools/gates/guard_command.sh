#!/usr/bin/env bash
# Blocks shell commands that cause irreversible damage.
# Built in: repository protections. Project-specific hardware operations: .agents/guard.conf.
# Harness-independent. Input: the command as arguments, or JSON on stdin with tool_input.command.
# Exit: 0 allow, 2 block (reason on stderr).
set -uo pipefail

if [ "$#" -gt 0 ]; then
  cmd="$*"
else
  cmd="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print((d.get("tool_input") or d).get("command",""))' 2>/dev/null)"
fi
[ -z "$cmd" ] && exit 0

block() {
  {
    echo "BLOCKED by guard_command: $1"
    echo "Command: $cmd"
    echo "This operation is irreversible or destroys data. Stop and ask the user for explicit confirmation; do not look for another way to run it."
  } >&2
  exit 2
}

echo "$cmd" | grep -qE 'git[[:space:]]+push[^|;&]*(--force|-f\b)' && block "force push"
echo "$cmd" | grep -qE 'git[[:space:]]+(reset[[:space:]]+--hard|clean[[:space:]]+-[a-z]*f)' && block "discarding uncommitted work"

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
conf="$root/.agents/guard.conf"
if [ -f "$conf" ]; then
  while IFS=$'\t' read -r regex reason || [ -n "$regex" ]; do
    case "$regex" in ''|\#*) continue ;; esac
    echo "$cmd" | grep -qiE -- "$regex" && block "${reason:-rule in .agents/guard.conf}"
  done <"$conf"
fi
exit 0
