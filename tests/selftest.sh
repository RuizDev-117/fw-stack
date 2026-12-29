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
add_fixture() { cp -r "$kit"/tests/fixtures/project/. .; }   # minimal code with placeholder values

echo "== repository"
cd "$kit" || exit 1
for d in skills/*/; do
  name="$(basename "$d")"
  grep -qx "name: $name" "$d/SKILL.md" || { echo "FAIL  $d: name does not match folder"; fails=$((fails + 1)); }
done

echo "== fresh project, before any code"
project fresh --harness all --ci github
expect "brief and spec templates are valid" 0 python3 tools/spec/check_spec.py
expect "roles doctor" 0 python3 tools/agents/roles.py doctor
expect "generated subagents are current" 0 python3 tools/agents/roles.py sync-claude --check
expect "full gate passes" 0 tools/gates/gate.sh full
expect "CI gate passes before any code" 0 tools/gates/gate.sh ci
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
mkdir -p .github/workflows && echo mine >.github/workflows/fw-gate.yml
expect "existing .gitignore line intact" 0 grep -qx secret.key .gitignore
echo mine >brief.md; echo old >tools/gates/gate.sh
"$kit/install.sh" "$work/keep" --ci github --force >/dev/null
expect "--force keeps the CI workflow" 0 grep -qx mine .github/workflows/fw-gate.yml
expect "--force keeps the brief" 0 grep -qx mine brief.md
expect "--force refreshes tools" 0 cmp tools/gates/gate.sh "$kit/template/tools/gates/gate.sh"

echo "== guard"
guard() { CLAUDE_PROJECT_DIR="$PWD" tools/gates/guard_command.sh "$@"; }
expect "force push blocked" 2 guard "git push --force"
expect "force push with global options blocked" 2 guard "git -C dir -c a=b push -uf origin main"
expect "force push by refspec blocked" 2 guard "git push origin +main"
expect "hard reset with global options blocked" 2 guard "git -C dir reset --hard"
expect "normal command allowed" 0 guard "git push origin main"
expect "branch name ending in -f allowed" 0 guard "git push -u origin fix-f"
for bypass in "git push --no-verify" "git commit --no-verify -m x" "git commit -n -m x" "git commit -an -m x" \
              "git merge --no-verify topic" "git config core.hooksPath /dev/null" "git config --unset core.hooksPath" \
              "git -c core.hooksPath=/dev/null commit -m x" "GATE_SKIP='HOST_TEST LINT' git push" \
              "export GATE_SKIP=LINT && git push"; do
  expect "check bypass blocked: $bypass" 2 guard "$bypass"
done
for normal in "git commit -m 'explain --no-verify and -n'" "git push -n origin main" "git commit --amend --no-edit" \
              "git config core.hooksPath .githooks" "git config --get core.hooksPath 2>/dev/null" \
              "GATE_SKIP=BUILD tools/gates/gate.sh ci && git push" "git log -n 5"; do
  expect "allowed: $normal" 0 guard "$normal"
done
hook() { printf '%s' "$1" | CLAUDE_PROJECT_DIR="$PWD" "${@:2}"; }
expect "hook input: force push blocked" 2 hook '{"tool_input":{"command":"git push --force"}}' tools/gates/guard_command.sh
expect "hook input: normal command allowed" 0 hook '{"tool_input":{"command":"ls"}}' tools/gates/guard_command.sh
expect "unreadable hook input blocks" 2 hook 'not json' tools/gates/guard_command.sh
mkdir "$work/nopython" && printf '#!/bin/sh\nexit 127\n' >"$work/nopython/python3" && chmod +x "$work/nopython/python3"
expect "guard without python3 blocks" 2 hook '{"tool_input":{"command":"ls"}}' env PATH="$work/nopython:$PATH" tools/gates/guard_command.sh
expect "file check without python3 reports" 2 hook '{"tool_input":{"file_path":"x.c"}}' env PATH="$work/nopython:$PATH" tools/gates/check_file.sh
printf 'flashtool[^|;&]*burn\tfuse write\n' >.agents/guard.conf
expect "project rule blocks" 2 guard "flashtool -p x burn KEY"
expect "unrelated command allowed" 0 guard "flashtool write app.bin"
printf 'flashtool.*burn  fuse write\n' >.agents/guard.conf
expect "rule without TAB blocks instead of failing open" 2 guard "ls"
expect "check_spec rejects rule without TAB" 1 python3 tools/spec/check_spec.py
printf 'flash(tool\tbad\n' >.agents/guard.conf
expect "invalid regex blocks instead of failing open" 2 guard "ls"

echo "== dynamic allocation"
alloc() { printf '%s\n' "$1" >"$work/alloc.cpp"; CLAUDE_PROJECT_DIR="$work" tools/gates/check_file.sh "$work/alloc.cpp"; }
for heap in 'int *p = new int;' 'Foo *f = new Foo(1);' 'Foo *f = new ns::Foo;' 'int *p = new int[4];' 'delete p;' \
            'delete[] p;' 'auto f = std::make_unique<Foo>();' 'void *p = malloc(4);' "char c = '\"'; int *p = new int;"; do
  expect "heap use found: $heap" 2 alloc "$heap"
done
for clean in '// a new frame; delete it later' '/* start a new frame */' 'log("new frame");' 'Foo(const Foo &) = delete;' \
             '#include <new>' 'int renew = 1;' 'int *p = new int; /* NOLINT(alloc): init only */'; do
  expect "not heap use: $clean" 0 alloc "$clean"
done

echo "== brief checks"
project brief
add_fixture
spec=(python3 tools/spec/check_spec.py)
expect "complete brief passes strict" 0 "${spec[@]}" --strict
wrong() {  # wrong <what> <sed expression> <file> <text the checker must report>
  cp "$3" "$work/backup"; sed -i "$2" "$3"
  if cmp -s "$3" "$work/backup"; then echo "FAIL  $1: the edit changed nothing"; fails=$((fails + 1)); return; fi
  "${spec[@]}" >"$work/out" 2>&1
  if grep -q "^ERROR.*$4" "$work/out"; then echo "ok    detects $1"
  else echo "FAIL  does not detect $1"; cat "$work/out"; fails=$((fails + 1)); fi
  cp "$work/backup" "$3"
}
wrong "a pin used twice" 's/^| P2 | LINK_RX/| P1 | LINK_RX/' brief.md "P1 used 2 times"
wrong "a reserved pin" 's/^| P2 | LINK_RX/| P8 | LINK_RX/' brief.md "P8 (LINK_RX) is reserved"
limit() { wrong "reserved pins written as '$1'" "s/^\(| Reserved[^|]*|\)[^|]*|/\1 $1 |/" brief.md "$2"; }
limit "P1-P8" "'P1-P8' is not a pin name"
limit "P1–P8" "'P1–P8' is not a pin name"
limit "P1..P8" "'P1..P8' is not a pin name"
limit "P1 to P8" "'P1 to P8' is not a pin name"
limit "P2 and P8" "'P2 and P8' is not a pin name"
limit "P2 (flash)" "'P2 (flash)' is not a pin name"
limit "p2" "P2 (LINK_RX) is reserved"
wrong "a missing limit row" '/^| Reserved/d' brief.md "limit row 'reserved' not found"
wrong "two pins in one row" 's/^| P2 | LINK_RX/| P2-P4 | LINK_RX/' brief.md "'P2-P4' is not a pin name"
wrong "a boot-mode pin without reason" 's/^| P2 | LINK_RX/| P7 | LINK_RX/' brief.md "sampled at reset"
wrong "an output on an input-only pin" 's/^| P3 | ACTUATOR/| P6 | ACTUATOR/' brief.md "input-only"
wrong "an output without reset state" 's/low, actuator off \[SCH1 §1\]//' brief.md "no state at reset"
wrong "a repeated bus address" 's/^| U2 | PART-B | link | none.*/| U2 | PART-B | bus | 0x10 | | |\n| U4 | PART-C | bus | 0x10 | | |/' brief.md "share bus address 0x10"
wrong "an unknown signal" 's/LINK_TX, LINK_RX/LINK_TX, LINK_CTS/' brief.md "LINK_CTS"
wrong "an unlisted document" 's/^| DS1 |/| DS9 |/' brief.md "DS1"
wrong "a missing heading" 's/^## 5. Pins/## 5. Pinout/' brief.md "section 'Pins'"
wrong "approval with TODO left" 's/| Out of scope | none/| Out of scope | TODO/' brief.md "approved but"
wrong "pins.h that differs from the brief" 's/P3, out/P4, out/' platform/pins.h "does not name P3"
wrong "a signal missing in pins.h" '/PIN_LINK_RX/d' platform/pins.h "PIN_LINK_RX is missing"
wrong "a requirement without a test plan" '/^| REQ-SYS-002/d' docs/spec/verification.md "REQ-SYS-002"
sed -i 's/^Status: approved/Status: draft/' brief.md
expect "release refuses a draft brief" 1 "${spec[@]}" --strict

echo "== project with code"
project code --ci github
add_fixture
printf '#include "vendor_sdk.h"\n\nint gpio_on(void);\n\nint gpio_on(void)\n{\n    return sdk_set(1);\n}\n' >platform/gpio.c
expect "platform/ code needing SDK headers passes lint" 0 tools/gates/gate.sh quick
stop() { echo '{"stop_hook_active":false}' | CLAUDE_PROJECT_DIR="$PWD" .claude/hooks/stop_gate.sh; }
expect "stop hook allows finishing" 0 stop
printf '/** @brief x */\nint bad(void) { return 0; }\n' >core/bad.c
expect "stop hook refuses broken code" 2 stop
git add -A && git -c user.name=t -c user.email=t@t commit -qm broken --no-verify
expect "stop hook refuses broken code already committed" 2 stop
rm core/bad.c
expect "stop hook allows finishing after the fix" 0 stop
rm -f .agents/gate-logs/host_test.log
stop && expect "stop hook does not repeat a gate that passed" 1 test -e .agents/gate-logs/host_test.log
cp .agents/fw.env "$work/fw.env"
sed -i 's/^HOST_TEST_CMD=.*/HOST_TEST_CMD=""/' .agents/fw.env
expect "gate refuses an empty test command" 1 tools/gates/gate.sh quick
expect "stop hook refuses an empty test command" 2 stop
cp "$work/fw.env" .agents/fw.env
cp core/hex.c "$work/hex.c"
# The sleep keeps the run longer than the timeout on any machine, so the kill always lands mid-run.
expect "killed mutation run" 124 timeout 5 python3 tools/test/mutate.py --src core/hex.c \
  --build "cd test/host && cmake --build --preset host" --test "sleep 1; cd test/host && ctest --preset host"
sleep 1
expect "sources restored after the kill" 0 cmp core/hex.c "$work/hex.c"
sed -i "s/^Status: approved/Status: draft/" brief.md
expect "CI gate passes on a draft in development" 0 env FUZZ_SECONDS=3 tools/gates/gate.sh ci
sed -i "s/^Status: draft/Status: approved/" brief.md
expect "release gate refuses a missing BUILD_CMD" 1 env GATE_SKIP="HOST_TEST LINT DOC COVERAGE FUZZ MUTATION" tools/gates/gate.sh release
expect "release gate" 0 env GATE_SKIP=BUILD FUZZ_SECONDS="${FUZZ_SECONDS:-15}" tools/gates/gate.sh release
sed 's/^/      /' "$work/out"

echo
[ "$fails" -eq 0 ] && echo "selftest: all checks passed" || echo "selftest: $fails failed"
[ "$fails" -eq 0 ]
