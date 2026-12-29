#!/usr/bin/env bash
# Installs fw-stack into an existing firmware project.
#
# Usage: ./install.sh <project> [--harness LIST] [--ci github] [--force]
#   --harness  comma-separated: claude,codex,cursor,gemini,opencode,all   (default: claude)
#   --ci       github: install .github/workflows/fw-gate.yml
#   --force    upgrade: overwrite the kit's own files (skills, tools, hooks, agent prompts).
#              Project files (spec, reference, configuration, rules) are never overwritten.
#
# Claude Code is the primary harness. Other harnesses use the same files through the
# adapters described in docs/harness/.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
dst="" harness="claude" ci="" force=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --harness) harness="$2"; shift 2 ;;
    --ci) ci="$2"; shift 2 ;;
    --force) force=1; shift ;;
    -h|--help) sed -n '2,11p' "$0"; exit 0 ;;
    *) dst="$1"; shift ;;
  esac
done
[ -n "$dst" ] && [ -d "$dst" ] || { echo "usage: ./install.sh <project> [--harness LIST] [--ci github] [--force]" >&2; exit 1; }
dst="$(cd "$dst" && pwd)"
[ "$harness" = "all" ] && harness="claude,codex,cursor,gemini,opencode"

copied=0 kept=0
kit_owned() {
  case "$1" in
    .agents/skills/*|.agents/agents/*|tools/*|.githooks/*|.claude/hooks/*|test/host/fuzz/run_fuzz.sh) return 0 ;;
    *) return 1 ;;
  esac
}
copy_tree() {  # copy_tree <src-dir> <dst-subdir> : copies every file, keeps existing unless --force
  local src="$1" sub="$2" f rel target
  while IFS= read -r -d '' f; do
    rel="${f#"$src"/}"
    case "$rel" in ci/*) continue ;; esac
    target="$dst/${sub:+$sub/}$rel"
    if [ -e "$target" ] && { [ -z "$force" ] || ! kit_owned "${sub:+$sub/}$rel"; }; then
      echo "  kept: ${sub:+$sub/}$rel"; kept=$((kept + 1)); continue
    fi
    mkdir -p "$(dirname "$target")"
    cp -p "$f" "$target"; copied=$((copied + 1))
  done < <(find "$src" -type f -print0)
}

link_skills() {  # link_skills <dir> : <dir>/skills -> ../.agents/skills
  local dir="$dst/$1"
  mkdir -p "$dir"
  if [ -e "$dir/skills" ] && [ ! -L "$dir/skills" ]; then
    echo "  kept: $1/skills (exists and is not a link; link it to .agents/skills manually)"
  else
    ln -sfn ../.agents/skills "$dir/skills"; echo "  link: $1/skills -> ../.agents/skills"
  fi
}

echo "fw-stack -> $dst"
copy_tree "$here/template" ""
copy_tree "$here/skills" ".agents/skills"

IFS=',' read -r -a list <<<"$harness"
for h in "${list[@]}"; do
  case "$h" in
    claude)
      copy_tree "$here/adapters/claude" ""
      link_skills .claude
      if (cd "$dst" && python3 tools/agents/roles.py sync-claude >/dev/null 2>&1); then
        echo "  claude: .claude/agents generated from .agents/agents (one subagent per panel seat)"
      else
        echo "  claude: run 'python3 tools/agents/roles.py sync-claude' (needs Python 3.11+)"
      fi
      ;;
    gemini) copy_tree "$here/adapters/gemini" ""; echo "  gemini: GEMINI.md imports AGENTS.md; skills read from .agents/skills (docs/harness/gemini-cli.md)" ;;
    codex|cursor|opencode) echo "  $h: reads AGENTS.md and .agents/skills natively (docs/harness/$h.md)" ;;
    *) echo "unknown harness: $h" >&2; exit 1 ;;
  esac
done

if [ "$ci" = "github" ]; then
  mkdir -p "$dst/.github/workflows"
  if [ -e "$dst/.github/workflows/fw-gate.yml" ] && [ -z "$force" ]; then
    echo "  kept: .github/workflows/fw-gate.yml"
  else
    cp "$here/template/ci/github/fw-gate.yml" "$dst/.github/workflows/fw-gate.yml"; echo "  ci: .github/workflows/fw-gate.yml"
  fi
fi

chmod +x "$dst"/tools/gates/*.sh "$dst"/tools/agents/*.py "$dst"/tools/spec/*.py "$dst"/tools/test/*.py \
         "$dst"/test/host/fuzz/*.sh "$dst"/.githooks/* "$dst"/.agents/skills/*/scripts/*.sh 2>/dev/null || true
[ -d "$dst/.claude/hooks" ] && chmod +x "$dst"/.claude/hooks/*.sh

if git -C "$dst" rev-parse --git-dir >/dev/null 2>&1; then
  git -C "$dst" config core.hooksPath .githooks && echo "  git: core.hooksPath = .githooks"
else
  echo "  git: not a repository; run 'git init && git config core.hooksPath .githooks' later"
fi

if [ -n "$(tail -c1 "$dst/.gitignore" 2>/dev/null)" ]; then echo >>"$dst/.gitignore"; fi
for entry in ".agents/runs/" ".agents/gate-logs/" ".agents/trail/" ".verify/" "build/" "test/host/build/" "*.mutbak"; do
  grep -qxF "$entry" "$dst/.gitignore" 2>/dev/null || echo "$entry" >>"$dst/.gitignore"
done

if [ -f "$dst/CLAUDE.md" ] && [[ ",$harness," == *",claude,"* ]] && ! grep -q '@AGENTS.md' "$dst/CLAUDE.md"; then
  echo "WARNING: existing CLAUDE.md does not import AGENTS.md; add '@AGENTS.md' as its first line."
fi

cat <<EOF

Installed: $copied files copied, $kept kept.

Next (details in docs/GUIDE.md of the fw-stack repository):
  1. Put your datasheets, schematics and SDK/RTOS/tool manuals in docs/reference/
     and list them in docs/reference/INDEX.md.
  2. Open Claude Code in the project and run /fw-plan: it fills docs/spec/,
     .agents/fw.env, .agents/guard.conf and .agents/checks.conf from those documents.
  3. Optional: /setup-models to map roles to the models you have, then
     python3 tools/agents/roles.py sync-claude
  4. Check: python3 tools/spec/check_spec.py && tools/gates/gate.sh quick
EOF
