# Codex CLI (adapter)

| Capability | In Codex | Notes |
|---|---|---|
| Rules | Reads `AGENTS.md` natively | Nothing to install |
| Skills | Reads `.agents/skills/` natively | Nothing to install |
| Command guard | Not wired | Configure Codex's approval or sandbox mode so device-programming commands need confirmation; `guard.conf` documents which ones |
| Per-file checks, stop gate | Not wired | Enforced at commit (`pre-commit`), push (`pre-push`) and in CI |
| Subagents / panels | `python3 tools/agents/roles.py run <role> --prompt-file <f>` | Runs each seat's harness CLI headless; exit 3 → do the work in the session |

Install: `./install.sh <project> --harness codex` (adds nothing harness-specific; installs the shared files).
