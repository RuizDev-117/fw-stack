#!/usr/bin/env bash
# Blocks shell commands that cause irreversible damage.
# Built in: repository protections. Project-specific hardware operations: .agents/guard.conf.
# Harness-independent. Input: the command as arguments, or JSON on stdin with tool_input.command.
# A malformed rule blocks every command until it is fixed: a guard that cannot be read must not allow.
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

git='git([[:space:]]+-[cC][[:space:]]+[^[:space:]]+|[[:space:]]+--?[a-zA-Z][^[:space:]]*)*[[:space:]]+'   # git and its global options
echo "$cmd" | grep -qE "${git}push[^|;&]*[[:space:]](--force|-[a-zA-Z]*f\b|\+)" && block "force push"
echo "$cmd" | grep -qE "${git}(reset[^|;&]*[[:space:]]--hard|clean[^|;&]*[[:space:]](--force|-[a-zA-Z]*f))" && block "discarding uncommitted work"

root="${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}"
conf="$root/.agents/guard.conf"
if [ -f "$conf" ]; then
  while IFS=$'\t' read -r regex reason || [ -n "$regex" ]; do
    case "$regex" in ''|\#*) continue ;; esac
    [ -n "$reason" ] || block "malformed rule in .agents/guard.conf (need <regex><TAB><reason>): $regex"
    echo "$cmd" | grep -qiE -- "$regex" 2>/dev/null
    case $? in
      0) block "$reason" ;;
      1) ;;
      *) block "invalid regex in .agents/guard.conf: $regex" ;;
    esac
  done <"$conf"
fi
exit 0
