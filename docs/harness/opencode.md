# OpenCode (adapter)

| Capability | In OpenCode | Notes |
|---|---|---|
| Rules | Reads `AGENTS.md` natively | Nothing to install |
| Skills | Reads `.agents/skills/` natively | Nothing to install |
| Command guard | Not wired | Use OpenCode's permission settings to require approval for device-programming commands; `guard.conf` documents which ones |
| Per-file checks, stop gate | Not wired | Enforced at commit (`pre-commit`), push (`pre-push`) and in CI |
| Subagents / panels | `python3 tools/agents/roles.py run <role> --prompt-file <f>` | Exit 3 → do the work in the session |

Install: `./install.sh <project> --harness opencode`.
