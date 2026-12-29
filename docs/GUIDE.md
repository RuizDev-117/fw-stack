# fw-stack guide

Step by step: install, configure, define the project, develop, test, release. Section 11 describes every file.

## 1. How it fits together

```
                 ┌───────────────────────── your agent harness ─────────────────────────┐
                 │  Claude Code (primary) · Codex · Cursor · Gemini CLI · OpenCode · …    │
                 └───────────────┬───────────────────────────────┬──────────────────────┘
                                 │ reads                         │ delegates by role
                 ┌───────────────▼──────────────┐   ┌────────────▼─────────────┐
   always on     │ AGENTS.md (rules)            │   │ tools/agents/roles.py    │
   on demand     │ .agents/skills/* (SKILL.md)  │   │ .agents/models.toml      │──► other models / vendors
                 │ .agents/agents/* (roles)     │   └──────────────────────────┘
                 └───────────────┬──────────────┘
                                 │ must pass
                 ┌───────────────▼─────────────────────────────────────────────────┐
   enforcement   │ tools/gates/*  ◄── agent hooks · git hooks (.githooks) · CI      │
                 │ tools/spec/check_spec.py · tools/test/mutate.py · test/host/*    │
                 └─────────────────────────────────────────────────────────────────┘
   definition      docs/spec/* (what to build, the source of truth)
   sources         docs/reference/* (datasheets, schematics, SDK/RTOS/tool manuals you provide)
   trail           .agents/trail/decisions.tsv (show-me-your-work, for long or unattended runs)
```

- **Rules** (`AGENTS.md`) are short and universal.
- **Skills** are procedures and principles loaded only when their description matches the task.
- **Roles** decouple skills from models (`MODEL-ROLES.md`).
- **Gates** are plain scripts. Agent hooks call them when the harness supports hooks; git hooks and CI call them always. A rule that matters is enforced by a gate, not only written in Markdown.

## 2. Requirements

| Tool | Why | Debian / Ubuntu |
|---|---|---|
| git, bash, Python ≥ 3.11 | scripts, `tomllib` | `apt install git python3` |
| CMake ≥ 3.25, Ninja | host test build | `apt install cmake ninja-build` |
| gcc and clang + compiler-rt | tests, sanitizers, fuzzing | `apt install gcc clang libclang-rt-dev` (or `libclang-rt-<ver>-dev`) |
| clang-tidy, clang-format, cppcheck | static analysis | `apt install clang-tidy clang-format cppcheck` |
| doxygen | header documentation gate | `apt install doxygen` |
| gcovr, lizard | coverage, complexity | `pip install gcovr lizard` |
| Your SDK and toolchain | firmware build | whatever your platform uses |
| An agent harness | runs the agent | Claude Code (primary); Codex, Cursor, OpenCode, Gemini CLI via adapters |

If fuzzing fails to link with `libclang_rt.asan… not found`, install the compiler-rt package matching your clang version.

## 3. Install

```bash
git clone https://github.com/RuizDev-117/fw-stack.git
cd my-firmware-project && git init            # if it is not a repository yet
../fw-stack/install.sh . --ci github        # Claude Code, the primary harness
```

The installer:
- copies the template and the skills (`skills/` → `.agents/skills/`) without overwriting existing files; to upgrade, `--force` refreshes the kit's own files (skills, tools, hooks, agent prompts) and never touches your spec, configuration or rules;
- for Claude Code (default): `CLAUDE.md` (imports `AGENTS.md`), hooks in `.claude/settings.json`, `.claude/skills → .agents/skills`, one subagent per panel seat in `.claude/agents/` ([docs/harness/claude-code.md](harness/claude-code.md));
- with `--harness codex,cursor,opencode,gemini` (or `all`): Gemini gets `GEMINI.md`; Codex, Cursor, OpenCode and Gemini read `AGENTS.md` (or its import) and `.agents/skills/` natively ([docs/harness/](harness/README.md));
- sets `git config core.hooksPath .githooks` and adds build and run folders to `.gitignore`;
- with `--ci github`: `.github/workflows/fw-gate.yml`.

On Windows without symlink support, copy `.agents/skills` into `.claude/skills` instead and re-copy after updates.

## 4. Provide the reference documents

The kit contains no hardware or platform facts: no pin lists, register values, timing limits, RTOS constants or programming-tool commands. The agent takes them only from documents you provide (`principle-cite-the-source`):

1. Put in `docs/reference/` (or link) the MCU datasheet and reference manual, errata, the board schematic, datasheets of external parts, the SDK and RTOS documentation for the pinned versions, and the programming-tool manual.
2. List each in `docs/reference/INDEX.md` with a short ID (`DS1`, `RM1`, `ER1`, `SCH1`…).
3. Every fact used in the spec, the code comments and the project rules is cited as `[<ID> §<section>]`. `check_spec.py` rejects citations to unlisted documents.

If a fact is not in any document, the agent asks you instead of answering from memory.

## 5. Configure the project: commands and rules

`fw-plan` fills these from the documents above; you can also edit them directly.

| File | Content |
|---|---|
| `.agents/fw.env` | `BUILD_CMD`, `SIZE_CMD`, `TARGET_CMD`, `FW_PORT` for your SDK and board (each must set up its own SDK environment, since git hooks and CI do not inherit your shell); host test, lint and complexity limits come preset |
| `.agents/guard.conf` | One rule per irreversible operation of your programming tools (fuses, readout protection, secure boot, permanent locks, destructive erase): `<regex><TAB><reason [ID §section]>`. The guard blocks matching commands |
| `.agents/checks.conf` | Constructs your code must not use (the RTOS's infinite timeout, aborting error macros on runtime paths…): `<regex><TAB><instruction [ID §section]>`. Checked on every edit and commit |
| `.clang-tidy` | Add the SDK's error types to `bugprone-unused-return-value.CheckedReturnTypes` |
| `Doxyfile` | Add SDK, vendor and generated folders to `EXCLUDE` |

Hardware-independent code lives in `core/`. Until it exists, the gate skips the steps that need it (a release does not). Check: `tools/gates/gate.sh quick`.

## 6. Configure models

Ask your agent: *"Run the setup-models skill."* It lists installed CLIs, asks which model ids you can use, fills `.agents/models.toml` and shows the role table. Verify any time:

```bash
python3 tools/agents/roles.py doctor
```

With a single model, every role resolves to it or to `inherit`; everything still works. Models from different vendors make review and attack panels stronger.

## 7. Define the project (plan)

Ask: *"Use fw-plan to define this project."* The agent interviews you section by section and fills `docs/spec/`, citing your reference documents. Order matters; each step constrains the next:

| Step | File | You decide |
|---|---|---|
| 0 | `docs/reference/INDEX.md` | the documents every later step cites |
| 1 | `00-product.md` | purpose, environment (temperature, supply, EMC), lifetime, certification targets, failure consequences |
| 2 | `10-platform.md` + `fw.env`, `guard.conf`, `checks.conf` | MCU, SDK with **pinned version**, toolchain, build system, IDE and debugger, RTOS, bootloader, clock tree, irreversible tool operations, forbidden constructs |
| 3 | `20-hardware.md` + `pins.toml` | power tree, buses (speed, addresses, pull-ups), every pin with direction, pull, level, boot state; reserved, boot-mode and input-only pins with their source |
| 4 | `30-architecture.md` | layers, components, tasks, interrupts and priorities, queues with overflow policy, state machines, boot order |
| 5 | `40-resources.md` + `budget.toml` | flash/RAM per component, stacks, CPU load (period, WCET), storage endurance, timing and power budgets |
| 6 | `50-communication.md` | every interface: framing, integrity, timeouts, retries, versioning, malformed input |
| 7 | `60-reliability.md` | safe state per output, failure modes table, watchdogs, brownout, power loss, update and rollback, crash signatures |
| 8 | `70-verification.md` | every requirement → method (unit, property, fuzz, HIL, soak…) → pass criterion |

Requirements are written as `**REQ-<AREA>-<NNN>**: testable statement`. Significant choices with alternatives go through `arena`; the chosen design is written into the spec section it governs.

`check_spec.py` turns the definition into something checkable:

```bash
python3 tools/spec/check_spec.py            # development: structural errors only
python3 tools/spec/check_spec.py --strict   # release: no TODO, all values measured and cited, every host REQ has a named test
```

It rejects: duplicate pins or signals, reserved pins, boot-mode pins without justification, outputs on input-only pins, outputs without a documented boot state (strict), memory over budget with margin, stack margin below 25 %, CPU load per core above the limit, non-rate-monotonic priorities (warning), requirements missing from the verification plan, citations to documents not in the index, MCU pin data without a source (strict), no irreversible operation declared in `guard.conf` (strict).

## 8. Decision trail

Following pstack's `show-me-your-work`: during long, autonomous or multi-phase work, and work you review after stepping away, the agent logs one row per decision to `.agents/trail/decisions.tsv` (timestamp, phase, decision, why, evidence, result), using `.agents/skills/show-me-your-work/scripts/log.sh`. Failed approaches are rows too, so a reviewer sees what was tried and why it was dropped.

The log is local by default; commit it (`git add -f`) when a reviewer needs the trail. At the end of the run the agent summarises it. Decisions that change the product (pins, budgets, architecture, protocol, failure handling) are also written into `docs/spec/`, which stays the source of truth.

## 9. Develop

Start every multi-step task with *"fw-mode: <task>"*. The router classifies it and follows a playbook:

| Task | What the agent does |
|---|---|
| Feature / driver | reads spec and datasheet → `arena` if several designs → `host-tdd` for `core/` → thin `platform/` → header docs → `break-it` → `verify-on-target` → `simplify` → `gate.sh full` |
| Bug | reproduces → failing test → fix cause → after 2 failed attempts `attack-premise` → regression test or fuzz corpus entry |
| Refactor | pins behaviour with tests → small green steps → size delta |
| Review | `review-panel` across models, author excluded |
| Release | `release-gate` |

What runs automatically:

| Event | Claude Code | Git (all harnesses) | CI |
|---|---|---|---|
| Shell command | `guard_command.sh` blocks force push, hard reset and every rule in `guard.conf` | — | — |
| File edited | `check_file.sh`: format, allocation, unsafe libc, Doxygen in `.c`, every rule in `checks.conf` | — | — |
| Agent says "done" | `gate.sh quick` must pass | — | — |
| Commit | — | `check_file.sh` on staged files; `check_spec.py` when the spec, the reference index or `guard.conf` changed | — |
| Push | — | `gate.sh full` | `gate.sh release` (host steps), firmware build |
| Nightly | — | — | long fuzzing, mutation testing |

For harnesses without hooks, git hooks and CI are the enforcement. Configure the harness's own approval or sandbox mode so that hardware-programming commands need confirmation.

## 10. Test and release

`docs/TESTING.md` explains the testing strategy layer by layer. In practice:

```bash
tools/gates/gate.sh quick      # while iterating
tools/gates/gate.sh full       # definition of done; pre-push
tools/gates/gate.sh release    # before tagging: + coverage, fuzzing, mutation, strict spec
```

Then ask: *"Run release-gate."* It checks evidence the scripts cannot see (target logs, soak results, production configuration) and answers GO / NO-GO with blockers.

## 11. What each file does

| Path | Purpose |
|---|---|
| `AGENTS.md` | Rules for every session: architecture, code rules, roles, forbidden operations, definition of done |
| `.agents/fw.env` | Project commands and limits (empty firmware commands until `fw-plan`) |
| `.agents/models.toml` | Roles, harness commands, model inventory |
| `.agents/skills/fw-mode` | Router: classifies tasks, playbooks, principle index |
| `.agents/skills/fw-plan` | Project definition into `docs/spec/` |
| `.agents/skills/setup-models` | Fills `models.toml` |
| `.agents/skills/host-tdd` | Test-first development on the host |
| `.agents/skills/break-it` | Adversarial testing |
| `.agents/skills/verify-on-target` | Evidence on hardware or emulator |
| `.agents/skills/review-panel` | Multi-model review and consolidation |
| `.agents/skills/arena` | Competing designs, rubric, judge; result written into the spec |
| `.agents/skills/simplify` | Removes needless code and complexity |
| `.agents/skills/attack-premise` | Breaks fix loops by testing assumptions |
| `.agents/skills/release-gate` | Production readiness decision |
| `.agents/skills/show-me-your-work` | Decision trail for long or unattended runs |
| `.agents/skills/principle-*` | Design rules: cite the source, simplicity, C/C++, ISRs, states, resources, errors, fail-safe, documentation |
| `.agents/agents/*` | Harness-neutral subagent prompts, each bound to a role |
| `tools/gates/gate.sh` | quick / full / release verification levels |
| `tools/gates/guard_command.sh` | Blocks irreversible commands |
| `tools/gates/check_file.sh` | Fast per-file checks |
| `tools/gates/lint.sh` | clang-tidy, cppcheck, lizard |
| `tools/agents/roles.py` | Role resolution, parallel runs, subagent generation |
| `tools/spec/check_spec.py` | Spec validation and traceability |
| `tools/test/mutate.py` | Mutation testing |
| `test/host/` | CMake presets: host (ASan+UBSan), coverage, tsan, fuzz |
| `docs/spec/` | Project definition, source of truth |
| `docs/reference/` | Your datasheets, schematics and manuals, indexed and cited |
| `.agents/guard.conf`, `.agents/checks.conf` | Project rules for irreversible operations and forbidden constructs |
| `.githooks/` | pre-commit and pre-push gates |
| `Doxyfile`, `.clang-format`, `.clang-tidy` | Documentation and code style enforcement |

## 12. Extending

When you correct the agent twice for the same thing:
- machine-checkable → add it to a gate (`check_file.sh`, `.clang-tidy`, `check_spec.py`);
- a procedure → a new skill in `.agents/skills/<name>/SKILL.md` (lower-case name matching the folder); to share it upstream, add it to `skills/` in the fw-stack repository;
- a design rule → a new `principle-*` skill and one line in the index of `fw-mode`.

Keep `AGENTS.md` under ~100 lines: everything in it costs context in every session.

## 13. Troubleshooting

| Symptom | Fix |
|---|---|
| `tomllib` not found | Python ≥ 3.11 required |
| Fuzz preset fails to link (`libclang_rt`) | install compiler-rt for your clang version |
| `roles.py run` fails for one harness | check `[harness.*].cmd` flags against `<cli> --help` |
| Skills not visible in Claude Code | check the `.claude/skills` symlink; re-run `install.sh` |
| Subagent seats do not match `models.toml` | `python3 tools/agents/roles.py sync-claude`; CI runs `sync-claude --check` |
| Doxygen gate fails on vendor headers | add their folder to `EXCLUDE` in `Doxyfile` |
| `<file>.mutbak` left in `core/` | a mutation run was killed hard; `mv <file>.mutbak <file>` |
| Every command is blocked by the guard | a line in `guard.conf` is malformed; `check_spec.py` names it |
| Mutation run reports "tests fail after restoring" | another process edited sources during the run; re-run on a clean tree |
