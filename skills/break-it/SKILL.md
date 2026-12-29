---
name: break-it
description: Adversarial testing of firmware code to find defects before production - attack-surface analysis, property tests, fuzzing, fault injection, time-wrap and resource-exhaustion tests, mutation testing. Use after implementing a feature or driver, before a release, or when code handles external input, timing or faults.
---
# break-it

Goal: make the code fail on the host or bench, not in the field. This skill writes tests; it does not fix code. Every failure found becomes a failing test, then goes to `host-tdd` (playbook B of `fw-mode`).

## 1. Map the attack surface
List, for the code under test:
| Surface | Questions |
|---|---|
| External input | What bytes, lengths, rates can arrive? From where (serial links, radio, network, sensors, persistent storage)? |
| Time | Timeouts, periods, tick wrap, clock drift, events arriving early, late, twice, never |
| Concurrency | Which contexts touch shared state? What interleavings exist? |
| Resources | What runs out: queue slots, buffers, heap, stack, flash endurance, file handles? |
| Faults | Peripheral NACK, bus stuck, sensor disconnected or out of range, CRC errors, brownout, reset mid-write |
| State | Can any input sequence reach an invalid or stuck state? |

## 2. Delegate attackers by role
Write the attack-surface table and the code paths to `.agents/runs/break-<feature>.md`, then:
- **Claude Code:** spawn the `test-breaker` seats (`test-breaker`, `test-breaker-2`, …) in the same turn, with that file as the task.
- **Other harnesses:** `python3 tools/agents/roles.py run break --prompt-file .agents/runs/break-<feature>.md --exclude <author-model>`
Prompt each attacker: "Write host tests (Unity) and fuzz targets that make this code fail. Each test states the requirement it attacks. Do not modify production code."
Exit code 3 → write the attacks yourself.

## 3. Techniques, cheapest first
1. **Property tests** for invariants (round-trip, never-delivers-corrupt-data, bounded output).
2. **Fuzz targets** (`test/host/fuzz/fuzz_*.c`) for every function consuming external bytes. Assert invariants inside the target, not only "no crash".
3. **Fault injection through fakes:** every port function returns each error it can return, at each call position.
4. **Time attacks:** start counters at `UINT32_MAX - k`; events at 0, 1, period-1, period, period+1.
5. **Resource exhaustion:** fill every queue and buffer; verify the documented overflow policy.
6. **Corrupted state:** write invalid enum values and garbage into state structs; verify detection and recovery.
7. **Mutation testing** (`MUTATION_CMD`): surviving mutants are untested behaviour. Write a test for each, or justify it as equivalent.

## 4. Triage
For each failure: minimal reproducer as a host test or corpus file, the requirement it violates, severity. Hand fixes to `host-tdd`. Keep every reproducer in the suite as a regression test.
