# Claude Code (primary harness)

fw-stack is written and tested for Claude Code first. Every capability the skills use is native here; other harnesses get the same rules and skills through their adapters and degrade where a capability is missing.

## What the installer sets up

| Piece | File | Purpose |
|---|---|---|
| Rules | `CLAUDE.md` → `@AGENTS.md` | Claude Code loads `CLAUDE.md`; it imports the shared rules |
| Skills | `.claude/skills` → `../.agents/skills` (symlink) | Skills load on demand; invoke explicitly with `/fw-mode`, `/fw-start`, … |
| Command guard | `.claude/settings.json` → `PreToolUse` (Bash) → `tools/gates/guard_command.sh` | Blocks force push, hard reset, skipping the git hooks and every rule in `.agents/guard.conf` **before** the command runs |
| Protected files | `.claude/settings.json` → `permissions.ask` | Claude Code asks you before it edits the gates, the hooks or the commands in `fw.env` |
| Per-file checks | `PostToolUse` (Edit, Write, MultiEdit) → `tools/gates/check_file.sh` | Format, allocation, unsafe libc, Doxygen placement, rules in `.agents/checks.conf`, fed back to the agent at once |
| Stop gate | `Stop` → `.claude/hooks/stop_gate.sh` → `gate.sh quick` | The agent cannot finish while host tests or lint fail, even on committed code; a second consecutive failure is handed to you |
| Subagents | `.claude/agents/*.md`, generated | One subagent per panel seat, each pinned to a model from `.agents/models.toml` |

## Subagents and roles

`python3 tools/agents/roles.py sync-claude` turns each prompt in `.agents/agents/` into native subagents:

- a role whose panel resolves to three Claude-harness models gives `fw-reviewer`, `fw-reviewer-2`, `fw-reviewer-3`, each with its own `model:`;
- models listed in `policy.author` (the model you code with) never get a review, break or judge seat;
- a role no Claude-harness model satisfies gives one subagent with `model: inherit`.

Skills spawn all seats of a panel in the same turn. Seats that resolve to other harnesses run through `roles.py run`.

Commit `.claude/agents/` so CI and teammates use the same seats. `roles.py sync-claude --check` fails when the committed copy no longer matches `models.toml` and `.agents/agents/`; the `fw-gate` workflow runs it.

## Daily use

```bash
claude                     # in the project root
/fw-start                  # once, to turn brief.md into a project
fw-mode: <task>            # every multi-step task
/hooks                     # confirm the three hooks are active
```

## Notes

- Start `claude` from a shell where your SDK environment is available if you want the agent to run SDK commands directly; `BUILD_CMD` sets up its own environment for hooks and CI.
- Interactive tools (serial monitors, TUIs) block the agent; let it flash and capture logs with a timeout, or run the monitor yourself.
