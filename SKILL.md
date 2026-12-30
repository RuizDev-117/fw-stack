---
name: fw-stack
description: Installs fw-stack, an engineering kit for AI agents writing production C/C++ firmware on any MCU, SDK or RTOS. It adds to a firmware project a hardware brief, spec templates, 21 skills (fw-start, fw-mode, principles, review, release gate), gate scripts and git hooks that stop unchecked or unsafe changes. Use when the user wants to start a firmware project with fw-stack, add it to an existing project, or upgrade it.
---
# fw-stack

This skill only installs the kit. The working skills (`fw-start`, `fw-mode` and the rest, in `skills/`) run from inside the project after installation, because they rely on the brief, gates and checkers that the installer puts there. Do not run them from this directory.

## Install into a project

1. Ask which directory is the firmware project root. If it does not exist, create it and run `git init` there once the user agrees.
   If this skill's directory is inside that project (for example `<project>/.claude/skills/fw-stack`), stop: the installer links `.claude/skills` to the project's skills and cannot do it while the kit sits there. Ask the user to install this skill at user level instead (`npx skills add RuizDev-117/fw-stack -g`, or their agent's user-level skills directory), remove the copy from the project, and start again.
2. Before running anything, tell the user what the installer writes to the project:
   - `brief.md`, `AGENTS.md`, `docs/spec/`, `docs/reference/`, `.clang-format`, `.clang-tidy`, `Doxyfile`
   - `.agents/` (skills, review agents, configuration) and `tools/` (gates, brief checker, mutation testing)
   - `test/host/` (CMake host tests and fuzzing)
   - `.githooks/` and the git setting `core.hooksPath = .githooks`, so every commit and push runs the checks
   - for Claude Code: `CLAUDE.md`, `.claude/settings.json`, a stop hook in `.claude/hooks/`, `.claude/skills` linked to `.agents/skills`, and one subagent per review seat in `.claude/agents/`
   - entries in `.gitignore`

   Files that already exist are kept. Nothing outside the project is changed.
3. Run, with the absolute path of this skill's directory:

   ```bash
   bash "<this-skill-dir>/install.sh" <project> [--harness claude|codex|cursor|gemini|opencode|all] [--ci github]
   ```

   `--harness` defaults to `claude`. `--ci github` adds `.github/workflows/fw-gate.yml`.
4. Show the user the installer's output, including any `kept:` line or warning.
5. Next steps for the user:
   1. Fill in `brief.md` with what they know about the hardware, `TODO` for the rest. Datasheets and schematic go in `docs/reference/`.
   2. Open a new agent session in the project, so it loads the project's skills, and run `/fw-start`.
   3. Then one task at a time: `fw-mode: <task>`.

## Upgrade

Run the same command with `--force`. It replaces only the kit's own files (skills, tools, hooks, agent prompts). The brief, spec, reference documents, configuration and CI workflow are never overwritten.

## Requirements

`git`, `python3` 3.11 or newer, `cmake`, `ninja-build`, `gcc`, `clang`, `clang-tidy`, `clang-format`, `cppcheck`, `doxygen`; `gcovr` and `lizard` from pip. The installer itself needs only `bash`, `git` and `python3`.

## Contents

| Path | What it is |
|---|---|
| `install.sh` | Installer |
| `skills/` | The 21 skills, copied to `.agents/skills` |
| `template/` | Brief, spec templates, gates, hooks, test setup |
| `adapters/` | Files for Claude Code and Gemini CLI |
| `docs/` | Guide, testing, model roles, per-agent setup |

Source and issues: https://github.com/RuizDev-117/fw-stack (MIT).
