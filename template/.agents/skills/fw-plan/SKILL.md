---
name: fw-plan
description: Define a firmware project or a new product revision before writing code - reference documents, platform and toolchain, hardware and pin map, architecture and tasks, memory and timing budgets, communication, reliability and verification plan. Use at project start, when adding a major subsystem, or when the spec in docs/spec is missing or stale.
---
# fw-plan

The output is `docs/spec/` filled in and passing `python3 tools/spec/check_spec.py`, plus the project's `.agents/fw.env`, `.agents/guard.conf` and `.agents/checks.conf`. No production code is written in this skill.

## Rules
- Hardware and platform facts come only from `docs/reference/` or the user, with citations (`principle-cite-the-source`). Missing document → ask for it; do not proceed on recalled values.
- Ask the user for facts no document holds (purpose, environment, certification). Ask once per section, grouped; do not invent requirements.
- Every requirement gets an ID `REQ-<AREA>-<NNN>` and must be testable: a number, a condition, a limit.
- Decisions with real alternatives go to `arena` (role `reason`); the chosen design is written into the spec section it governs, and the run keeps a decision trail (`show-me-your-work`).
- Prefer the simplest platform and architecture that meets the requirements (`principle-simplicity`).

## Order (each step depends on the previous)

| Step | Output | Decide |
|---|---|---|
| 0 | `docs/reference/INDEX.md` | Collect the documents: MCU datasheet and reference manual, errata, board schematic, external parts, SDK and RTOS docs, programming-tool manual. One ID each |
| 1 | `00-product.md` | Purpose, users, operating environment (temperature, supply, EMC), lifetime, safety and certification targets, failure consequences |
| 2 | `10-platform.md` + `.agents/fw.env` + `.agents/guard.conf` + `.agents/checks.conf` | MCU and why; SDK and **pinned version**; toolchain; build system; IDE/debugger; RTOS; language; generated files; clock tree. Commands for build, size and target tests. Every irreversible operation of the programming tools (guard rules). RTOS/SDK constructs the code must not use (check rules). All cited |
| 3 | `20-hardware.md` + `pins.toml` | Power tree; every pin with signal, direction, pull, level, boot state; reserved, boot-mode and input-only pins of the part and the board, with `source` |
| 4 | `30-architecture.md` | Layers and components; task table; interrupts and priorities; IPC with overflow policy; state machines; boot sequence; error propagation |
| 5 | `40-resources.md` + `budget.toml` | Flash/RAM per component with margin; stacks; CPU load per task (period, WCET); storage endurance; timing and power budgets |
| 6 | `50-communication.md` | Every interface: physical layer, framing, integrity, timeouts, retries, versioning, behaviour on malformed input |
| 7 | `60-reliability.md` | Failure modes table (cause → detection → reaction → safe state); watchdogs; brownout; power loss during writes; update and rollback; crash signatures to look for in target logs |
| 8 | `70-verification.md` | Each REQ → test method (unit, property, fuzz, HIL, soak, inspection) and pass criterion |

## Checks before finishing
1. `python3 tools/spec/check_spec.py` passes: no pin conflicts, no reserved or boot-mode pin used without justification, budgets within margin, CPU load below limit, every REQ mapped, every citation pointing to a listed document.
2. Role `review` reads the whole spec with this prompt: "Find contradictions, missing failure modes, untestable requirements, uncited hardware facts and over-engineering." Address each finding or record why not.
3. Summarise the decisions for the user and list open questions.
