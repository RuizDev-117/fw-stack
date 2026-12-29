# fw-stack

An engineering method for AI coding agents applied to production C/C++ firmware on any MCU, SDK or RTOS. It hardcodes no models and contains no hardware data: every chip and board fact comes from documents you provide.

The agent plans before coding, writes simple code that is easy to maintain, tests on the host before touching hardware, attacks its own work with independent models, proves behaviour on the target, and does not report "done" without evidence. The rules that matter are enforced by scripts, not only written down.

## How it is built

| Layer | What it is | Depends on the agent tool? |
|---|---|---|
| **Content** | `AGENTS.md` rules, 21 skills (`SKILL.md`, open Agent Skills format), spec templates, design principles | No: plain Markdown |
| **Verification** | Gates, spec checker, mutation tester, host tests, git hooks, CI | No: bash, Python and CMake that run with or without an agent |
| **Adapters** | The few files that tell a tool where the other two layers are | Yes, and nothing else does |

**Primary harness: Claude Code.** Everything is native there: hooks block irreversible commands before they run, check every edited file and keep the agent working until the gate passes; panels run as native subagents, one per model seat. Codex, Cursor, OpenCode and Gemini CLI read the same rules and skills through their adapters, with git hooks and CI enforcing the gates. See [docs/harness/](docs/harness/README.md).

## What you get

- **Rules** (`AGENTS.md`): architecture layers, C/C++ production rules, simplicity limits, forbidden operations, definition of done.
- **Skills**: a task router, project planning, a decision trail, host TDD, adversarial testing, target verification, multi-model review and design arena, simplification, release gate, and 9 design principles.
- **Dynamic model roles**: skills request `review`, `break`, `judge`… and `.agents/models.toml` maps roles to whatever models you have, with vendor diversity and author exclusion. See [docs/MODEL-ROLES.md](docs/MODEL-ROLES.md).
- **Cited hardware facts**: datasheets, schematics and SDK/RTOS/tool manuals go in `docs/reference/`; the agent cites them (`[DS1 §7.2]`) and asks when a fact is missing instead of recalling it. Project-specific guard and check rules live in `.agents/guard.conf` and `.agents/checks.conf`.
- **Decision trail**: `show-me-your-work`, one TSV row per decision during long or unattended runs.
- **Project definition**: spec templates for platform, pins, architecture, memory and CPU budgets, communication, reliability and verification, with a checker for pin conflicts, budgets, citations and requirement traceability.
- **Verification**: host tests with ASan/UBSan, property tests, libFuzzer, coverage and mutation testing. See [docs/TESTING.md](docs/TESTING.md).
- **A worked example** ([examples/frame-parser](examples/frame-parser)) that passes every layer, including the defects that mutation testing found in it.

## Quick start (Claude Code)

```bash
git clone https://github.com/RuizDev-117/fw-stack.git
cd my-firmware-project
../fw-stack/install.sh . --ci github          # --harness codex,cursor,opencode,gemini for others
```
1. Put your datasheets, schematics and SDK/RTOS/tool manuals in `docs/reference/` and list them in `INDEX.md`.
2. Run `claude` in the project, then `/fw-plan` to define the project.
3. Every task: `fw-mode: <task>`.

Full walkthrough: [docs/GUIDE.md](docs/GUIDE.md).

## Skills only

The skills follow the Agent Skills standard and live in `skills/`, so the `skills` CLI can install them into any supported agent:

```bash
npx skills add RuizDev-117/fw-stack
```

This installs the procedures and principles only. The gates, spec templates, checkers and host-test scaffold come with `install.sh`; skills that call them expect a project set up that way.

## Repository layout

```
skills/        the skills (source of truth; installed into .agents/skills/)
template/      project files: AGENTS.md, .agents config, tools, test/host, docs/spec, hooks, CI
adapters/      harness glue: Claude Code (primary), Gemini CLI
docs/          GUIDE, TESTING, MODEL-ROLES, harness/
examples/      frame-parser: a verified example of every testing layer
tests/         selftest.sh: installs the kit into scratch projects and checks it (run in CI)
install.sh     installer
```

## Credits

The role-based model routing, playbook router, on-demand principles, decision trail (show-me-your-work), multi-model review, primary-harness-plus-adapters layout and "prove it on the real surface" ideas come from [pstack](https://github.com/cursor/plugins) by Lauren Tan ([@poteto](https://github.com/poteto)), MIT licensed. fw-stack is an independent project, not affiliated with Cursor or the author. Its content is written for embedded firmware.

## License

[MIT](LICENSE) © 2026 Alejandro Martinez Ruiz
