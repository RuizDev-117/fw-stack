# Cursor (adapter)

| Capability | In Cursor | Notes |
|---|---|---|
| Rules | Reads `AGENTS.md` natively | Nothing to install |
| Skills | Reads `.agents/skills/` natively | Nothing to install |
| Command guard | Not wired | Keep command approval on for device-programming commands; `guard.conf` documents which ones |
| Per-file checks, stop gate | Not wired | Enforced at commit (`pre-commit`), push (`pre-push`) and in CI |
| Subagents / panels | `python3 tools/agents/roles.py run <role> --prompt-file <f>` | Exit 3 → do the work in the session |

Install: `./install.sh <project> --harness cursor`.
