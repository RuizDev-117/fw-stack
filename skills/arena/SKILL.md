---
name: arena
description: Get independent design proposals from several models for one firmware decision - task architecture, state machine, driver API, memory layout, low-power strategy, protocol - and consolidate the best design with a rubric written beforehand. Use only for decisions with several reasonable alternatives; not for small changes.
---
# arena (design mode)

Candidates write designs, not code. No files are modified.

1. **Task file** `.agents/runs/arena-<topic>.md`:
   - problem, hard constraints (MCU, RAM/flash left, latency, power, standards), relevant sections of `brief.md` and `docs/spec/`;
   - required answer format: task table (priority, core, stack, trigger), IPC with overflow policy, state table, public API prototypes, failure handling, risks, estimated RAM/flash.
2. **Rubric first**, in `.agents/runs/arena-<topic>-rubric.md`, before reading any answer:
   | Criterion | Weight |
   |---|---|
   | Meets every hard constraint | gate (fail = out) |
   | Simplicity: fewest tasks, states, lines, concepts | 25 |
   | Concurrency correctness | 20 |
   | Bounded resources, justified | 20 |
   | Invalid states unrepresentable | 15 |
   | Testability on host | 10 |
   | Failure handling and safe state | 10 |
3. **Candidates:** `python3 tools/agents/roles.py run reason --prompt-file <task-file>` (each candidate model answers independently; in Claude Code you may instead spawn one general subagent per `reason` model from `roles.py resolve reason`).
4. **Score:** anonymise answers as A, B, C; give rubric + answers to the `judge` subagent (Claude Code) or `roles.py run judge`, excluding every candidate model (`--exclude` each).
5. **Consolidate:** take the top design as base; add specific elements from others, citing the source. Write the result into the spec section it governs, and log the choice, the rejected candidates and the judge's reasons in the decision trail (`show-me-your-work`).
