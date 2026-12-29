#!/usr/bin/env bash
# Tests the kit the way a user meets it: installs it into scratch projects and checks behaviour.
# Usage: tests/selftest.sh        Exit: 0 all checks passed, 1 otherwise.
set -uo pipefail
kit="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
fails=0

expect() {  # expect <description> <expected exit code> <command...>
  local what="$1" want="$2" got; shift 2
  "$@" >"$work/out" 2>&1; got=$?
  if [ "$got" -eq "$want" ]; then echo "ok    $what"
  else echo "FAIL  $what (exit $got, expected $want)"; tail -n 25 "$work/out"; fails=$((fails + 1)); fi
}
project() {  # project <name> [install args] : fresh git project with the kit installed
  mkdir -p "$work/$1" && git -C "$work/$1" init -q
  "$kit/install.sh" "$work/$1" "${@:2}" >/dev/null && cd "$work/$1" || exit 1
}
add_example() {  # example code, tests, spec and rules over the installed template
  cp -r "$kit"/examples/frame-parser/{core,test,docs,.agents} .
  rm -f docs/spec/{00,10,20,30,40}-*.md   # the example only fills the spec files it demonstrates
}

echo "== repository"
cd "$kit" || exit 1
for f in CMakeLists.txt CMakePresets.json cmake/warnings.cmake fuzz/run_fuzz.sh; do
  expect "example scaffold matches template: $f" 0 cmp "template/test/host/$f" "examples/frame-parser/test/host/$f"
done
for f in .clang-tidy .clang-format; do
  expect "example matches template: $f" 0 cmp "template/$f" "examples/frame-parser/$f"
done
for d in skills/*/; do
  name="$(basename "$d")"
  grep -qx "name: $name" "$d/SKILL.md" || { echo "FAIL  $d: name does not match folder"; fails=$((fails + 1)); }
done

echo "== fresh project, before any code"
project fresh --harness all --ci github
expect "spec template is valid" 0 python3 tools/spec/check_spec.py
expect "roles doctor" 0 python3 tools/agents/roles.py doctor
expect "generated subagents are current" 0 python3 tools/agents/roles.py sync-claude --check
expect "full gate passes" 0 tools/gates/gate.sh full
expect "release gate refuses an empty project" 1 tools/gates/gate.sh release
printf '\n[[model]]\nid = "m1"\nharness = "claude"\nprovider = "p"\ntags = ["code", "review"]\n' >>.agents/models.toml
expect "stale subagents are detected" 1 python3 tools/agents/roles.py sync-claude --check
python3 tools/agents/roles.py sync-claude >/dev/null
expect "subagent check does not need the agent CLI" 0 env PATH=/usr/bin:/bin "$(command -v python3)" tools/agents/roles.py sync-claude --check

mkdir "$work/bin" && printf '#!/bin/sh\necho "$4"\n' >"$work/bin/claude" && chmod +x "$work/bin/claude"
head -c 200000 /dev/zero | tr '\0' x >"$work/brief.md"
expect "oversized brief is passed by file" 0 env PATH="$work/bin:$PATH" python3 tools/agents/roles.py run review --prompt-file "$work/brief.md"

echo "== installer keeps project files"
mkdir "$work/keep" && git -C "$work/keep" init -q && printf 'secret.key' >"$work/keep/.gitignore"
"$kit/install.sh" "$work/keep" >/dev/null && cd "$work/keep" || exit 1
expect "existing .gitignore line intact" 0 grep -qx secret.key .gitignore
echo mine >docs/spec/00-product.md; echo old >tools/gates/gate.sh
"$kit/install.sh" "$work/keep" --force >/dev/null
expect "--force keeps the spec" 0 grep -qx mine docs/spec/00-product.md
expect "--force refreshes tools" 0 cmp tools/gates/gate.sh "$kit/template/tools/gates/gate.sh"

echo "== guard"
guard() { CLAUDE_PROJECT_DIR="$PWD" tools/gates/guard_command.sh "$@"; }
expect "force push blocked" 2 guard "git push --force"
expect "normal command allowed" 0 guard "git push origin main"
printf 'flashtool[^|;&]*burn\tfuse write\n' >.agents/guard.conf
expect "project rule blocks" 2 guard "flashtool -p x burn KEY"
expect "unrelated command allowed" 0 guard "flashtool write app.bin"
printf 'flashtool.*burn  fuse write\n' >.agents/guard.conf
expect "rule without TAB blocks instead of failing open" 2 guard "ls"
expect "check_spec rejects rule without TAB" 1 python3 tools/spec/check_spec.py
printf 'flash(tool\tbad\n' >.agents/guard.conf
expect "invalid regex blocks instead of failing open" 2 guard "ls"

echo "== example as an installed project"
project example --ci github
add_example
mkdir platform
printf '#include "vendor_sdk.h"\n\nint gpio_on(void);\n\nint gpio_on(void)\n{\n    return sdk_set(1);\n}\n' >platform/gpio.c
expect "platform/ code needing SDK headers passes lint" 0 tools/gates/gate.sh quick
stop() { echo '{"stop_hook_active":false}' | CLAUDE_PROJECT_DIR="$PWD" .claude/hooks/stop_gate.sh; }
expect "stop hook allows finishing" 0 stop
printf '/** @brief x */\nint bad(void) { return 0; }\n' >core/bad.c
expect "stop hook refuses broken code" 2 stop
rm core/bad.c
cp core/frame.c "$work/frame.c"
expect "killed mutation run" 124 timeout 5 python3 tools/test/mutate.py --src core/frame.c \
  --build "cd test/host && cmake --build --preset host" --test "cd test/host && ctest --preset host"
sleep 1
expect "sources restored after the kill" 0 cmp core/frame.c "$work/frame.c"
expect "release gate refuses a missing BUILD_CMD" 1 env GATE_SKIP="HOST_TEST LINT DOC COVERAGE FUZZ MUTATION" tools/gates/gate.sh release
expect "release gate" 0 env GATE_SKIP=BUILD FUZZ_SECONDS="${FUZZ_SECONDS:-15}" tools/gates/gate.sh release
sed 's/^/      /' "$work/out"

echo
[ "$fails" -eq 0 ] && echo "selftest: all checks passed" || echo "selftest: $fails failed"
[ "$fails" -eq 0 ]
