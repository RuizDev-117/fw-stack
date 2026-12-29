---
name: setup-models
description: Configure which AI models fill each role (explore, implement, reason, review, break, judge, verify) in .agents/models.toml. Use after installing fw-stack, when a model or subscription is added or removed, or when roles.py doctor reports problems.
---
# setup-models

1. **Discover harnesses:** `python3 tools/agents/roles.py discover`. Only installed CLIs can be used for delegation.
2. **Build the inventory with the user.** For each installed harness, ask which model ids their account can run. Do not guess ids. For each model record:
   - `provider` (vendor; drives panel diversity),
   - `tags`: `fast`, `code`, `reasoning`, `review`, `long`. Assign from the user's experience, not marketing,
   - `rank` (strength, 1-10) and `cost` (1-10), relative to each other,
   - `alias` only if the harness's native subagent files need a short name.
3. **Edit `.agents/models.toml`:** replace the placeholder `[[model]]` blocks; set `enabled = true`.
4. **Verify the CLI flags** for each harness with one trivial prompt, e.g.
   `python3 tools/agents/roles.py run explore --prompt-file <(echo "Reply with OK")`. Fix `[harness.*].cmd` if a CLI rejects the flags.
5. **Validate:** `python3 tools/agents/roles.py doctor`. Every role should resolve, or knowingly fall back to `inherit`.
6. **Native subagents (Claude Code):** set `policy.author` in `models.toml` to the model the user codes with, then `python3 tools/agents/roles.py sync-claude` regenerates `.claude/agents/`, one subagent per panel seat, each pinned to a model from the inventory. Commit `.claude/agents/`; CI runs `sync-claude --check` to catch a stale copy.
7. Show the user the role → model table from `doctor`.

Guidance:
- Panels (`review`, `break`, `reason`) gain most from **different providers**: their errors are less correlated.
- One provider only is fine: panels then use different models of that provider, or `inherit`.
- Raise `cost` to keep a model out of cheap roles; set `enabled = false` to retire it without deleting it.
