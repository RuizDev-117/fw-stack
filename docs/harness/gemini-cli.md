# Gemini CLI (adapter)

| Capability | In Gemini CLI | Notes |
|---|---|---|
| Rules | `GEMINI.md` with `@./AGENTS.md` | Installed by `--harness gemini` |
| Skills | Reads `.agents/skills/` natively (workspace alias of `.gemini/skills/`) | Nothing to install; check with `/skills list` |
| Command guard | Not wired | Keep tool confirmation on for device-programming commands; `guard.conf` documents which ones |
| Per-file checks, stop gate | Not wired | Enforced at commit (`pre-commit`), push (`pre-push`) and in CI |
| Subagents / panels | `python3 tools/agents/roles.py run <role> --prompt-file <f>` | Exit 3 → do the work in the session |

Install: `./install.sh <project> --harness gemini`.
