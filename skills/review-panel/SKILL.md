---
name: review-panel
description: Multi-model defect review of a firmware diff - correctness, memory safety, concurrency, resource bounds, error handling, documentation and unnecessary complexity - consolidated into one prioritised list. Use before opening or merging a PR, or when the user asks for a review.
---
# review-panel

Reviewers never edit files. The lead consolidates; the user decides.

1. **Task file** `.agents/runs/review-<branch>.md`: intent of the change, `git diff <base>...HEAD`, governing sections of `brief.md` and `docs/spec/`, and the checklists below that apply.
2. **Run the panel**, all seats in the same turn:
   - **Claude Code:** spawn `fw-reviewer`, `fw-reviewer-2`, … (every seat present in `.claude/agents/`), each with the task file. If the diff touches ISRs, tasks, queues, shared data or multi-core code, also spawn the `concurrency-auditor` seats.
   - **Other harnesses, or seats on other harnesses:** `python3 tools/agents/roles.py run review --prompt-file <task-file> --exclude <author-model>`, adding the `concurrency-auditor` instructions (`.agents/agents/concurrency-auditor.md`) to the task file when needed.
3. **Consolidate** as lead:
   - merge duplicates; a finding raised by several independent models ranks higher;
   - discard findings without a concrete failure scenario;
   - classify: **ACT** (defect with scenario), **CONSIDER** (risk or simplification), **NOTED**, **DISMISSED** (with reason).
4. **Report** ACT items first, each with `file:line`, scenario, fix. End with: APPROVE / APPROVE WITH CHANGES / REJECT.

## Checklist (in order of impact)
1. Memory: buffer bounds, index validation, `memcpy` lengths from external data, pointers escaping scope, integer overflow in size math.
2. Errors: ignored return codes, error paths that leak resources or leave peripherals inconsistent.
3. Concurrency: unprotected shared data, ISR rules, priority inversion, lock order.
4. Resources: allocation after init, unbounded waits, queue overflow policy, stack size.
5. State: representable invalid states, non-exhaustive switches, multiple writers.
6. Hardware: init order, pin/clock configuration vs brief and datasheet, magic numbers without source.
7. Docs: public symbols documented per `principle-doxygen-headers`; documentation matches behaviour.
8. Simplicity: code, layers or generality that can be removed without changing behaviour.
