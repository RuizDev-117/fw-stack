# fw-stack

An engineering method for AI coding agents applied to production C/C++ firmware on any MCU, SDK or RTOS. It works with any agent harness, hardcodes no models and contains no hardware data: every chip and board fact comes from documents you provide.

The agent plans before coding, writes simple code that is easy to maintain, tests on the host before touching hardware, attacks its own work with independent models, proves behaviour on the target, and does not report "done" without evidence. The rules that matter are enforced by scripts, not only written down.

## What you get

- **Rules** (`AGENTS.md`): architecture layers, C/C++ production rules, simplicity limits, forbidden operations, definition of done.
- **21 skills** (`SKILL.md`, the open Agent Skills format): a task router, project planning, a decision trail, host TDD, adversarial testing, target verification, multi-model review and design arena, simplification, release gate, and 9 design principles.
- **Dynamic model roles**: skills request `review`, `break`, `judge`… and `.agents/models.toml` maps roles to whatever models you have, with vendor diversity and author exclusion. See [docs/MODEL-ROLES.md](docs/MODEL-ROLES.md).
- **Cited hardware facts**: datasheets, schematics and SDK/RTOS/tool manuals go in `docs/reference/`; the agent cites them (`[DS1 §7.2]`) and asks when a fact is missing instead of recalling it. Project-specific guard and check rules live in `.agents/guard.conf` and `.agents/checks.conf`.
- **Decision trail**: pstack's `show-me-your-work`, one TSV row per decision during long or unattended runs.
- **Project definition**: spec templates for platform, pins, architecture, memory and CPU budgets, communication, reliability and verification, with a checker for pin conflicts, budgets and requirement traceability.
- **Verification**: host tests with ASan/UBSan, property tests, libFuzzer, coverage and mutation testing; gates for agent hooks, git hooks and CI. See [docs/TESTING.md](docs/TESTING.md).
- **A worked example** ([examples/frame-parser](examples/frame-parser)) that passes every layer, including the defects that mutation testing found in it.

## Harness support

| Harness | Rules | Skills | Hooks | Subagents |
|---|---|---|---|---|
| Claude Code | `CLAUDE.md` → `AGENTS.md` | `.claude/skills` → `.agents/skills` | guard, per-file check, stop gate | generated from roles |
| Codex CLI | native `AGENTS.md` | native `.agents/skills` | git hooks + CI | via `roles.py run` |
| Cursor | native `AGENTS.md` | native `.agents/skills` | git hooks + CI | via `roles.py run` |
| OpenCode | native `AGENTS.md` | native `.agents/skills` | git hooks + CI | via `roles.py run` |
| Gemini CLI | `GEMINI.md` → `AGENTS.md` | `.gemini/skills` → `.agents/skills` | git hooks + CI | via `roles.py run` |

`.agents/` is the single source of truth; adapters only point to it.

## Quick start

```bash
git clone https://github.com/RuizDev-117/fw-stack.git
cd my-firmware-project
../fw-stack/install.sh . --harness all --ci github
```
Then, in your agent:
1. *"Run setup-models."* maps roles to your models.
2. *"Use fw-plan to define this project."* fills `docs/spec/`.
3. *"fw-mode: implement the UART link per REQ-COM-001..004."*

Full walkthrough: [docs/GUIDE.md](docs/GUIDE.md).

## Repository layout

```
template/      files installed into your project (.agents, tools, test/host, docs/spec, hooks, CI)
adapters/      harness-specific glue (Claude Code, Gemini CLI)
examples/      frame-parser: a verified example of every testing layer
docs/          GUIDE, TESTING, MODEL-ROLES
install.sh     installer
```

## Credits

The role-based model routing, playbook router, on-demand principles, decision trail (show-me-your-work), multi-model review and "prove it on the real surface" ideas come from [pstack](https://github.com/cursor/plugins) by Lauren Tan ([@poteto](https://github.com/poteto)), MIT licensed. fw-stack is an independent project, not affiliated with Cursor or the author. Its content is written for embedded firmware.

## License

[MIT](LICENSE) © 2026 Alejandro Martinez Ruiz
