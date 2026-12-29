#!/usr/bin/env bash
# Appends one decision row to the trail.
# Usage: log.sh <phase> <decision> <why> <evidence> <result>
# Env:   TRAIL_FILE overrides the default .agents/trail/decisions.tsv
set -euo pipefail

[ "$#" -eq 5 ] || { echo "usage: log.sh <phase> <decision> <why> <evidence> <result>" >&2; exit 2; }
root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
file="${TRAIL_FILE:-$root/.agents/trail/decisions.tsv}"
mkdir -p "$(dirname "$file")"
[ -s "$file" ] || printf 'ts\tphase\tdecision\twhy\tevidence\tresult\n' >"$file"

clean() { printf '%s' "$1" | tr '\t\r\n' '   ' | sed 's/  */ /g; s/^ //; s/ $//'; }
row="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
for field in "$@"; do
  row+=$'\t'"$(clean "$field")"
done
printf '%s\n' "$row" >>"$file"
