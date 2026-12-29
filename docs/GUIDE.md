# fw-stack guide

Reference for every part of the kit. To get a project running, the [README](../README.md) is enough.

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
   you decide      brief.md (product, pins, components, limits)
   design          docs/spec/* (derived from the brief)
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
- copies the template and the skills (`skills/` → `.agents/skills/`) without overwriting existing files; to upgrade, `--force` refreshes the kit's own files (skills, tools, hooks, agent prompts) and never touches your brief, spec, configuration, rules or CI workflow;
- for Claude Code (default): `CLAUDE.md` (imports `AGENTS.md`), hooks in `.claude/settings.json`, `.claude/skills → .agents/skills`, one subagent per panel seat in `.claude/agents/` ([docs/harness/claude-code.md](harness/claude-code.md));
- with `--harness codex,cursor,opencode,gemini` (or `all`): Gemini gets `GEMINI.md`; Codex, Cursor, OpenCode and Gemini read `AGENTS.md` (or its import) and `.agents/skills/` natively ([docs/harness/](harness/README.md));
- sets `git config core.hooksPath .githooks` and adds build and run folders to `.gitignore`;
- with `--ci github`: `.github/workflows/fw-gate.yml`. Its firmware build stays off until you add your SDK to the `firmware` job and set the repository variable `FW_BUILD_ENABLED` to `true`.

On Windows without symlink support, copy `.agents/skills` into `.claude/skills` instead and re-copy after updates.

## 4. The brief

`brief.md` is the only file you fill in. It has ten sections of tables: product, requirements, platform, power, pins, components, interfaces, safe state, documents, and limits.

- Write what you know, `none` for what does not apply, `TODO` for what you do not know yet.
- Fill it in yourself, answer the questions of `/fw-start`, or mix both: the agent asks only for the `TODO`s and writes your answers into the file.
- `Status: approved` is your signature. The agent does not generate firmware before it.
- Hardware facts carry their source, `[DS1 §7.2]`, with the document listed in section 9 and the file in `docs/reference/`. If a fact is in no document, the agent asks.

`python3 tools/spec/check_spec.py` reads the tables and reports: pins used twice, reserved or boot-mode pins, outputs on input-only pins, outputs without a reset state, repeated bus addresses, interfaces with unknown signals, citations to unlisted documents. It cannot know whether you copied a pin wrong from the schematic: `/fw-start` compares both, and the first test on the board confirms it.

## 5. What `/fw-start` generates

| Output | Content |
|---|---|
| `docs/spec/architecture.md` | Components, tasks, interrupts, queues, state machines, protocols, boot sequence |
| `docs/spec/budget.toml` | Flash, RAM, stacks and CPU load, checked against limits |
| `docs/spec/reliability.md` | Failure modes, watchdogs, power loss, updates |
| `docs/spec/verification.md` | Every requirement with its test method and pass criterion |
| `.agents/fw.env` | Build, size and target commands. They set up their own SDK environment: git hooks and CI do not inherit your shell |
| `.agents/guard.conf` | Irreversible operations of your tools, `<regex><TAB><reason>`: blocked before they run |
| `.agents/checks.conf` | SDK/RTOS constructs your code must not use, `<regex><TAB><instruction>`: checked on every edit |
| Skeleton | The SDK's minimal project, `platform/pins.h` compared with the brief, safe boot, and the first requirement with its test |

It ends when the gate passes and the firmware builds. Component drivers and features are later `fw-mode` tasks. If the hardware or the requirements change, edit the brief and run `/fw-start` again.

Hardware-independent code lives in `core/`. Until it exists, the gate skips the steps that need it (a release does not).

## 6. Configure models

Ask your agent: *"Run the setup-models skill."* It lists installed CLIs, asks which model ids you can use, fills `.agents/models.toml` and shows the role table. Verify any time:

```bash
python3 tools/agents/roles.py doctor
```

With a single model, every role resolves to it or to `inherit`; everything still works. Models from different vendors make review and attack panels stronger.

## 7. Checking the definition

```bash
python3 tools/spec/check_spec.py            # while working: contradictions are errors, gaps are warnings
python3 tools/spec/check_spec.py --strict   # release: approved, no TODO, values measured and cited,
                                            # every host-tested requirement has a test named after it
```

## 8. Decision trail

Following pstack's `show-me-your-work`: during long, autonomous or multi-phase work, and work you review after stepping away, the agent logs one row per decision to `.agents/trail/decisions.tsv` (timestamp, phase, decision, why, evidence, result), using `.agents/skills/show-me-your-work/scripts/log.sh`. Failed approaches are rows too, so a reviewer sees what was tried and why it was dropped.

The log is local by default; commit it (`git add -f`) when a reviewer needs the trail. At the end of the run the agent summarises it. Decisions that change the product (pins, budgets, architecture, protocol, failure handling) are also written into `brief.md` or `docs/spec/`.

## 9. Develop

After `/fw-start`, begin every multi-step task with *"fw-mode: <task>"*. The router classifies it and follows a playbook:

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
| Shell command | `guard_command.sh` blocks force push, hard reset, skipping the git hooks and every rule in `guard.conf` | — | — |
| Edit to `tools/`, `.githooks/`, `.claude/` or `fw.env` | asks you first (`permissions.ask`) | — | — |
| File edited | `check_file.sh`: format, allocation, unsafe libc, Doxygen in `.c`, every rule in `checks.conf` | — | — |
| Agent says "done" | `gate.sh quick` must pass on the current files, committed or not | — | — |
| Commit | — | `check_file.sh` on staged files; `check_spec.py` when the brief, the design, `pins.h` or a rules file changed | — |
| Push | — | `gate.sh full` | `gate.sh ci`; the firmware build once you enable it; `gate.sh release` on `v*` tags |
| Nightly | — | — | `gate.sh nightly`: long fuzzing, mutation testing |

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
| `.agents/fw.env` | Project commands and limits (empty firmware commands until `fw-start`) |
| `.agents/models.toml` | Roles, harness commands, model inventory |
| `.agents/skills/fw-mode` | Router: classifies tasks, playbooks, principle index |
| `.agents/skills/fw-start` | Completes and checks the brief, derives the design, generates the skeleton |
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
| `tools/gates/gate.sh` | Verification levels: quick, full, ci, nightly, release |
| `tools/gates/guard_command.sh` | Blocks irreversible commands |
| `tools/gates/check_file.sh` | Fast per-file checks |
| `tools/gates/lint.sh` | clang-tidy, cppcheck, lizard |
| `tools/agents/roles.py` | Role resolution, parallel runs, subagent generation |
| `tools/spec/check_spec.py` | Validates the brief, `pins.h`, budgets, citations and traceability |
| `tools/test/mutate.py` | Mutation testing |
| `test/host/` | CMake presets: host (ASan+UBSan), coverage, tsan, fuzz |
| `brief.md` | What you know and decide about the product and its hardware |
| `docs/spec/` | Design derived from the brief |
| `docs/reference/` | Your datasheets, schematics and manuals, listed in the brief |
| `.agents/guard.conf`, `.agents/checks.conf` | Project rules for irreversible operations and forbidden constructs |
| `.githooks/` | pre-commit and pre-push gates |
| `Doxyfile`, `.clang-format`, `.clang-tidy` | Documentation and code style enforcement |

## 12. Extending

When you correct the agent twice for the same thing:
- machine-checkable → add it to a gate (`check_file.sh`, `.clang-tidy`, `check_spec.py`);
- a procedure → a new skill in `.agents/skills/<name>/SKILL.md` (lower-case name matching the folder); to share it upstream, add it to `skills/` in the fw-stack repository;
- a design rule → a new `principle-*` skill and one line in the index of `fw-mode`.

Keep `AGENTS.md` under ~100 lines: everything in it costs context in every session.

## 13. Several projects

One clone of fw-stack serves every project; `install.sh` copies the kit into each one. Open one terminal per project and run `claude` inside its folder: each session loads only the rules, skills and hooks of that folder.

```
work/
├── fw-stack/     the kit; no firmware is developed here
├── project-a/    its own brief.md, .agents/, docs/, core/ …
└── project-b/
```

**What projects can still share**

| Resource | Risk | Do this |
|---|---|---|
| USB port | Two boards connected: the wrong one is flashed | Set `FW_PORT` in each `.agents/fw.env`, with a path that survives reconnection (on Linux, `/dev/serial/by-id/…`). Do not export it in your shell: the exported value overrides every project |
| SDK | Projects need different versions | `BUILD_CMD` loads its own SDK version instead of relying on the shell |
| Models | Filling the inventory again | Copy `.agents/models.toml` from another project, then `python3 tools/agents/roles.py sync-claude` |

**Update.** Each project keeps the version it was installed with; `git pull` in fw-stack changes no project. Commit first, then review the result with `git diff`:

```bash
cd fw-stack && git pull
cd ../project-a && ../fw-stack/install.sh . --force
```

`.claude/settings.json` is yours and is not overwritten: compare it with `adapters/claude/.claude/settings.json` after an update.

The guard and the prompts stop ordinary shortcuts, not a determined bypass. CI on a protected branch is the check nobody can skip from this computer.

**Two tasks in the same project.** Two agents in one folder overwrite each other's files. Give the second one a worktree, another folder of the same repository on its own branch. The kit must be committed first, or the new folder will not have it:

```bash
cd project-a
git worktree add ../project-a-uart -b uart
cd ../project-a-uart && claude
```

When the branch is merged: `git worktree remove ../project-a-uart`. Only one of them can use the board at a time.

## 14. Troubleshooting

| Symptom | Fix |
|---|---|
| `tomllib` not found | Python ≥ 3.11 required |
| Fuzz preset fails to link (`libclang_rt`) | install compiler-rt for your clang version |
| `roles.py run` fails for one harness | check `[harness.*].cmd` flags against `<cli> --help` |
| Skills not visible in Claude Code | check the `.claude/skills` symlink; re-run `install.sh` |
| Subagent seats do not match `models.toml` | `python3 tools/agents/roles.py sync-claude`; CI runs `sync-claude --check` |
| Doxygen gate fails on vendor headers | add their folder to `EXCLUDE` in `Doxyfile` |
| `<file>.mutbak` left in `core/` | a mutation run was killed hard; `mv <file>.mutbak <file>` |
| Every command is blocked by the guard | a line in `guard.conf` is malformed (`check_spec.py` names it), or `python3` is missing |
| Mutation run reports "tests fail after restoring" | another process edited sources during the run; re-run on a clean tree |
