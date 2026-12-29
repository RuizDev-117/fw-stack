---
name: fw-mode
description: Entry point for any firmware C/C++ task with more than one step - new project, feature, driver, bug, refactor, review or release. Classifies the task, picks a playbook, delegates by model role, loads only the principles that apply, and requires evidence before reporting success.
---
# fw-mode

## 1. Classify, then write the plan as a task list

| Type | Signal | Playbook |
|---|---|---|
| Start / plan | new project or board, schematic, brief, change of requirements or hardware | P |
| Investigate | "how does…", "why does…" | A |
| Bug | reset, hang, wrong value, intermittent failure | B |
| Feature / driver | new peripheral, protocol, task, mode | C |
| Refactor / migration | SDK upgrade, layer move, rename | D |
| Review | "review this diff / PR" | E |
| Release | "ready for production", tag, ship | F |

## 2. Playbooks

**P. Start / plan** → load `fw-start`. No production code while `brief.md` is not `Status: approved`.

**A. Investigate** (read-only)
1. Delegate reading to role `explore` when the area is large.
2. Answer with `file:line` for every claim and the spec section that governs it.

**B. Bug**
1. Reproduce. If it only happens on hardware, capture it with `verify-on-target`.
2. Write a host test that fails for the same root cause (`host-tdd`). If timing or hardware makes that impossible, say why.
3. Fix the cause, not the symptom. Re-run the failing test, then `tools/gates/gate.sh quick`.
4. Two failed fix attempts → load `attack-premise` before a third. Log refuted approaches in the decision trail (`show-me-your-work`).
5. Add the input that triggered the bug to the fuzz corpus or property tests.

**C. Feature / driver**
1. Read the governing sections of `brief.md` and `docs/spec/`, and the datasheet chapter. Note registers, timing, errata.
2. More than one reasonable design → `arena`. Write the chosen design into the spec section it governs.
3. Pure logic in `core/` with `host-tdd`. Thin `platform/` layer over the SDK.
4. Header documentation (`principle-doxygen-headers`).
5. `break-it` on the new code, then `verify-on-target`.
6. `simplify` on the diff. `tools/gates/gate.sh full`.

**D. Refactor / migration**
1. Pin current behaviour with host tests before changing anything.
2. Small steps; `gate.sh quick` green after each.
3. Compare `SIZE_CMD` before/after and report flash/RAM deltas.

**E. Review** → load `review-panel`.

**F. Release** → load `release-gate`.

## 3. Model roles
Delegate by role, never by model. In Claude Code, spawn the role's native subagents (one per seat, generated in `.claude/agents/`); otherwise `python3 tools/agents/roles.py run <role> --prompt-file <f> [--exclude <author>]`.
| Work | Role |
|---|---|
| Reading large areas, summaries | `explore` |
| Writing production code | `implement` |
| Design alternatives, root cause | `reason` |
| Finding defects in a diff | `review` (exclude the author) |
| Writing tests meant to break code | `break` (exclude the author) |
| Scoring candidates | `judge` (exclude every candidate author) |
| Running builds, tests, hardware | `verify` |
Exit code 3 = no model for that role: do it in this session.

**Missing capability:** if the harness lacks something a playbook uses (subagents, hooks, parallel runs, a browser), continue without it and state in one line what was skipped and what still enforces the result (git hooks, CI).

## 4. Principle index
Open a principle only when its condition holds.
| Principle | Load when |
|---|---|
| `principle-simplicity` | designing anything, adding an abstraction, a layer, a generic mechanism |
| `principle-c-cpp` | writing or reviewing any C/C++ code |
| `principle-cite-the-source` | using any MCU, board, part, SDK, RTOS or tool fact |
| `principle-isr-discipline` | writing or changing an ISR or interrupt-context callback |
| `principle-impossible-states` | modelling state: modes, state machines, flags |
| `principle-bounded-resources` | creating a task, queue, buffer, timer, or allocating memory |
| `principle-explicit-errors` | calling SDK APIs or designing a public API |
| `principle-fail-safe` | handling faults, watchdogs, power loss, boot, updates |
| `principle-doxygen-headers` | writing headers or comments |

Long, autonomous, multi-phase work, or work the user reviews after stepping away → keep a decision trail with `show-me-your-work`.

## 5. Final report
- What changed and why (3-5 lines), with spec references.
- Evidence: real output of the gate and, when applicable, the target log.
- Flash / RAM delta when the binary changed.
- What was not verified, and open risks.
- When a trail was kept: a summary of it (`show-me-your-work`, Review).
