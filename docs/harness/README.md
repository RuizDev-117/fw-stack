# Harness adapters

fw-stack has three layers. Only the last one depends on the agent tool:

1. **Content**: `AGENTS.md`, the skills (`SKILL.md`, open Agent Skills format), the spec and the principles. Plain Markdown.
2. **Verification**: gates, spec checker, mutation tester, host tests, git hooks, CI. Plain bash, Python and CMake; they run with or without an agent.
3. **Adapters**: the few files that tell a given tool where layers 1 and 2 are.

| Harness | Status | Adapter |
|---|---|---|
| Claude Code | **Primary**: all capabilities native (hooks, subagents, skills) | [claude-code.md](claude-code.md) |
| Codex CLI | Adapter: rules and skills native; gates via git hooks and CI | [codex.md](codex.md) |
| Cursor | Adapter: rules and skills native; gates via git hooks and CI | [cursor.md](cursor.md) |
| OpenCode | Adapter: rules and skills native; gates via git hooks and CI | [opencode.md](opencode.md) |
| Gemini CLI | Adapter: `GEMINI.md` import; skills native | [gemini-cli.md](gemini-cli.md) |

Paths reflect each tool's documentation at the time of writing and can change between versions. When a tool disappears, delete its adapter; layers 1 and 2 are unaffected. A new tool needs, at most, one file pointing to `AGENTS.md` and `.agents/skills/`.

Where a harness lacks a capability a skill uses, the agent continues without it and states what was skipped; git hooks and CI still enforce the gates (`fw-mode`, section 3).
