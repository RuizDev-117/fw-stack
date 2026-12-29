# Model roles: dynamic model assignment

## The problem
Hardcoding a model in a skill ("use model X for review") breaks when the model is renamed, retired, not in your subscription, or when a better one appears. It also ties the methodology to one vendor and one harness.

## How pstack does it
pstack (Lauren Tan's Cursor plugin) introduced the right idea: skills ask for a **role**, and a setup command maps roles to models. `/setup-pstack` detects the models available in the Cursor account and assigns them to roles (implementation, investigation, judgment, review), storing the choice in a Cursor rule file. Unassigned roles use defaults, a role can inherit the chat's model, and panel roles take a list whose length sets how many reviewers or candidates run. See the [pstack deep dive](https://flaviocopes.com/pstack/) for details.

## What fw-stack changes
fw-stack keeps the role idea and makes it independent of the harness and of any vendor:

| Aspect | fw-stack |
|---|---|
| Where the mapping lives | `.agents/models.toml`, plain TOML in the repository |
| How models are matched | **capability tags** (`fast`, `code`, `reasoning`, `review`, `long`), not names. A role states what it needs; any model with those tags qualifies |
| Availability | a model is a candidate only if its harness CLI is installed (`roles.py discover`) |
| Ordering | `prefer = "best"` (by your `rank`) or `"cheap"` (by your `cost`) per role |
| Panels | `panel = N`, capped by `policy.max_panel` for cost control |
| Diversity | `policy.diversity = "provider"`: panel seats go to different vendors first, so reviewers and attackers do not share blind spots |
| Independence | `exclude_author = true` on `review`, `break`, `judge`: the author model is never its own reviewer, attacker or judge |
| Fallback | no candidate → `inherit`: exit code 3 tells the agent to do the work itself, so nothing blocks |
| Execution | `roles.py run ROLE` calls each model's headless CLI in parallel and writes one output file per model |
| Native subagents | In Claude Code (primary harness), `roles.py sync-claude` generates one subagent per panel seat (`fw-reviewer`, `fw-reviewer-2`, …), each pinned to a model resolved from the role; `policy.author` keeps your coding model out of review, break and judge seats; `--check` fails in CI when the generated copy is stale |

## Roles
| Role | Used for | Default needs | Panel |
|---|---|---|---|
| `explore` | reading large code areas, summaries | `fast`, cheapest first | 1 |
| `implement` | production code | `code` | 1 |
| `reason` | design alternatives, root cause, arena candidates | `reasoning` | 3 |
| `review` | defect review of a diff | `review` | 3, author excluded |
| `break` | adversarial tests | `code` | 2, author excluded |
| `judge` | scoring candidates against a rubric | `reasoning` | 1, all candidate authors excluded |
| `verify` | running builds, tests, hardware scripts | `fast`, cheapest first | 1 |

Add roles freely: a skill only needs the role name to exist in `models.toml`.

## Setting it up
1. `python3 tools/agents/roles.py discover` lists installed harness CLIs.
2. Run the `setup-models` skill. It asks which model ids you can run and fills `[[model]]` entries with provider, tags, rank and cost.
3. `python3 tools/agents/roles.py doctor` shows the role → model table and configuration errors.
4. Re-run steps 2-3 whenever a model or subscription changes. Skills never change.

## Example inventory
Placeholders only: fill them with whatever models your harnesses can run.
```toml
[[model]]
id = "<strong-model-id>"
harness = "<harness-a>"
provider = "vendor-a"
tags = ["code", "reasoning", "review", "long"]
rank = 9
cost = 8
alias = "<short-name>"    # only if the harness's native subagent files need a short name

[[model]]
id = "<fast-model-id>"
harness = "<harness-a>"
provider = "vendor-a"
tags = ["fast", "code"]
rank = 5
cost = 2

[[model]]
id = "<other-vendor-model-id>"
harness = "<harness-b>"
provider = "vendor-b"
tags = ["code", "reasoning", "review"]
rank = 8
cost = 6
```
With this inventory: `review` → strong model + other-vendor model (the fast one lacks the `review` tag); `review --exclude <strong-model-id>` → other-vendor model; `explore` and `verify` → fast model.

## Harness commands
`[harness.*].cmd` defines how to send one prompt non-interactively. The defaults target current CLI versions (`claude -p`, `codex exec`, `gemini -p`, `opencode run`); flags change between versions, so `setup-models` verifies each with a one-line prompt. Any tool that accepts a prompt on the command line and prints the answer works, including local models behind a CLI.
