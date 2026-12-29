# Testing firmware to break it before production

Firmware for electronic systems must be critically stable: a defect that appears once a month on one unit appears daily across a fleet. This document explains how fw-stack finds defects, in which order, and why.

## 1. Principle: each defect class has a cheapest place to die

Testing is not one activity. Each layer catches a different class of defect at a different cost. Run the cheap layers on every change and the expensive ones before release. A defect caught on the host costs seconds; on the bench, hours; in the field, a recall.

| # | Layer | Catches | Tool in fw-stack | When | Cost |
|---|---|---|---|---|---|
| 1 | Specification review | Contradictions, untestable requirements, pin conflicts, budget overruns | `check_spec.py`, role `review` | before code | minutes |
| 2 | Compiler + static analysis | Integer conversions, UB patterns, null derefs, complexity | strict warnings, `clang-tidy`, `cppcheck`, `lizard` | every save | seconds |
| 3 | Unit tests (host) | Logic errors on known cases | Unity + CMake presets | every save | seconds |
| 4 | Property tests (host) | Logic errors on inputs nobody thought of | seeded random generators in Unity | every save | seconds |
| 5 | Sanitizers (host) | Buffer overflows, use-after-free, signed overflow, misaligned access, data races | ASan, UBSan, TSan presets | every test run | free with 3-4 |
| 6 | Fuzzing (host) | Crashes and invariant violations from hostile input | libFuzzer targets | CI + nightly | minutes-hours |
| 7 | Coverage | Code no test executes | gcovr thresholds | release gate | seconds |
| 8 | Mutation testing | Code executed but not *verified* | `tools/test/mutate.py` | release gate, nightly | minutes |
| 9 | Fault injection (host) | Wrong reaction to dependency errors | fakes returning every error | with 3 | seconds |
| 10 | Emulation | Boot, drivers against models, integration | the emulator your platform documentation lists, if any | CI | minutes |
| 11 | Hardware-in-the-loop | Peripheral configuration, timing, real interrupts | your HIL runner (`TARGET_CMD`) | per feature | minutes |
| 12 | Physical fault injection | Brownout, power loss mid-write, disconnected sensors, bus faults | bench + programmable supply / relays | per failure mode | hours |
| 13 | Stress and soak | Leaks, fragmentation, overflow over time, rare races | target, 24-72 h | before release | days |
| 14 | Environmental / compliance | Temperature, EMC, ESD behaviour | lab, pre-compliance | before certification | weeks |

Rule: **a defect found in a late layer gets a regression test in the earliest layer that can reproduce it.**

## 2. Static layer

- **Compiler**: `test/host/cmake/warnings.cmake` (`-Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion -Wswitch-enum -Wcast-align -Wdouble-promotion …` with `-Werror`). Use the same set in the firmware build. In the example, `-Wconversion` caught an implicit `int` promotion inside the CRC routine on the first build.
- **clang-tidy** (`.clang-tidy`): `bugprone-*`, `cert-*`, `clang-analyzer-*`, cognitive complexity and function size limits; return values of the SDK's error types (added during `fw-plan`) must be used.
- **cppcheck**: second opinion with different heuristics; catches what clang-tidy misses and vice versa.
- **lizard**: cyclomatic complexity ≤ 10, ≤ 60 lines, ≤ 5 parameters per function (`fw.env`). In the example it rejected the first version of the decoder (complexity 14, nesting 4); splitting it into one helper per state made it shorter and easier to test.

## 3. Unit tests on the host

Hardware-independent code lives in `core/` and compiles with the PC toolchain (`test/host/CMakeLists.txt`). Each `test/host/unit/test_*.c` is one executable registered in CTest.

```bash
cd test/host
cmake --preset host && cmake --build --preset host && ctest --preset host
```

Conventions:
- One behaviour per test, named after the requirement: `test_REQ_COM_002_crc_error`. `check_spec.py --strict` uses these names for traceability.
- Dependencies through small port structs; tests pass fakes. No SDK headers in `core/`.
- Mandatory cases: boundaries (0, 1, max, max+1), every error path, malformed input, every state-machine transition plus invalid ones, tick wrap, structures initialised from garbage memory.

## 4. Property-based tests

Example tests check cases you thought of. Property tests check **rules that must hold for every input**, over thousands of generated inputs:

| Property | Example |
|---|---|
| Round-trip | `decode(encode(x)) == x` |
| Detection | any single-bit error is never delivered as valid |
| Recovery | after any garbage prefix, the next valid frame is found |
| Bounds | output length ≤ maximum for any input |
| Idempotence | applying a configuration twice equals applying it once |
| Model equivalence | a ring buffer behaves like a simple reference queue under random push/pop |

Use a deterministic seeded generator (`xorshift32` in the example) and print the iteration on failure so it can be replayed. See `examples/frame-parser/test/host/unit/test_frame_props.c` (3 properties × 20 000 inputs, < 0.5 s).

## 5. Sanitizers

The `host` preset compiles everything with AddressSanitizer and UndefinedBehaviorSanitizer (`-fno-sanitize-recover=all`: the first error aborts the test).

- **ASan**: out-of-bounds reads/writes, use-after-free, stack overflow of locals. On the MCU these corrupt memory silently and crash minutes later somewhere else.
- **UBSan**: signed overflow, shifts by ≥ width, misaligned loads, invalid enum/bool values. The MCU compiler may optimise these into wrong code that passes bench tests.
- **TSan** (`tsan` preset): data races in code that can run on host threads (e.g. logic tested with pthreads standing in for tasks).

Sanitizers cost nothing extra once tests exist; they are why host testing finds defects the target never reports.

## 6. Fuzzing

Every function that consumes external bytes (serial links, radio, network, files, persistent storage) gets a libFuzzer target in `test/host/fuzz/fuzz_*.c`.

```bash
test/host/fuzz/run_fuzz.sh 60      # 60 s per target; crashes saved as fuzz/corpus/<target>/crash-*
```

- Assert **invariants** inside the target, not only "no crash": the example checks that every delivered frame re-encodes and re-decodes to itself.
- Keep the corpus in the repository; it is the regression suite for hostile input.
- CI runs 60 s per target per push; the nightly job runs 30 min. The example target ran 1.8 million inputs in 20 s without failure.
- A crash file reproduces with `build/fuzz/<target> <crash-file>`; turn it into a unit test before fixing.

## 7. Coverage

```bash
source .agents/fw.env && bash -c "$COVERAGE_CMD"   # fails under 90 % lines / 80 % branches of core/
```

Coverage tells you which code **no test executes**. It does not tell you whether the tests would notice a bug in the executed code. The example had 90 % branch coverage and still missed three real gaps (next section).

## 8. Mutation testing: testing the tests

`tools/test/mutate.py` inserts one small bug at a time (flipped comparison, `&&`↔`||`, off-by-one constant, deleted statement, inverted boolean return), rebuilds and runs the suite. Each bug the tests do not detect is a **surviving mutant**: behaviour that no test checks.

```bash
source .agents/fw.env && bash -c "$MUTATION_CMD"
```

What it found in the example (first run, 91.8 % score, 90 % branch coverage):
| Surviving mutant | Real gap |
|---|---|
| `memset` / state reset deleted from `frame_decoder_init` | No test initialised a decoder from garbage memory; tests passed only because static memory starts at zero. On the MCU a stack-allocated decoder would start in a random state. |
| `frame_decoder_init` deleted after a length error | No test checked recovery *after* a length error; without the reset the decoder stays stuck forever. |
| `received = 0` deleted | Redundant code (init already zeroes it): removed. |
| Recovery path for an invalid state value deleted | Never tested; added a RAM-corruption test. |

After adding three tests and deleting the redundant line: 98.2 %. The remaining mutant is **equivalent**: assigning `FRAME_ST_WAIT_SOF` after `memset(0)` changes nothing because the enum value is 0. It stays because it documents intent. Equivalent mutants are why the target is ≥ 80-90 %, not 100 %.

Mutation testing is the most direct answer to "how do I know my tests would catch a bug?". Run it on `core/` before every release and nightly in CI.

## 9. Fault injection

**On the host**, through fakes: every port function can be told to fail on its N-th call with each error it can return. Test the reaction (retry, safe state, error propagation) for each combination that matters. **On the target**, the failure-modes table in `60-reliability.md` drives physical tests:

| Fault | How to inject | Verify |
|---|---|---|
| Sensor disconnected / stuck | unplug, short to rail, fixed resistor | detection time, safe state, recovery when reconnected |
| Bus fault | hold SDA low, remove pull-up, inject noise | bus recovery, timeout, no task blocked |
| Brownout | programmable supply ramp below threshold and back | clean reset, no flash corruption, boot reason logged |
| Power loss during write | relay cuts power at random offsets during persistent writes (hundreds of cycles) | old or new value, never garbage |
| Communication errors | fuzzed frames over the real UART, framing-error storms | no reset, counters increment, link recovers |
| Watchdog | force a task to block | reset within timeout, cause recorded |

## 10. Time and long-run defects

- **Tick wrap**: a 32-bit millisecond counter wraps after 49.7 days. Bench tests never reach it; the field always does. Test time arithmetic at `UINT32_MAX - n` (`test_timeutil.c`), and on target start the tick counter near the wrap if the RTOS allows it.
- **Counters**: every counter has a width that cannot overflow in the product lifetime, or saturates.
- **Soak**: 24-72 h at nominal load, logging minimum free heap, stack high-water marks, reset count and latency every minute. Pass: no reset, heap and high-water marks flat after warm-up.
- **Time acceleration**: run periodic logic with a simulated clock on the host for years of simulated time in seconds.

## 11. Concurrency

Races rarely show in tests; prevent them by design and attack them deliberately:
1. Design: one owner per resource, queues between tasks (`30-architecture.md`); role `review` with the `concurrency-auditor` instructions on every diff touching shared data.
2. Host: TSan on logic that can run on threads.
3. Target stress: all interrupts at maximum rate plus all tasks loaded, with randomised delays inserted in debug builds to widen race windows.

## 12. Emulation and hardware-in-the-loop

- **Emulators**, where the platform documentation provides one, run the real firmware image in CI without boards: boot sequence, task start-up, protocol handling over virtual serial ports. Use them only for requirements the spec accepts emulator evidence for.
- **HIL**: `test/target/<feature>/` with numeric pass criteria per requirement. The `verify` role runs them and returns logs, never claims.

## 13. Adversarial agents

The model that wrote code shares its blind spots with its tests. fw-stack separates them:
- `break-it` sends the attack surface to role `break`, excluding the author model (`--exclude`). With models from different providers configured, attackers have decorrelated blind spots.
- Attackers write tests only; fixes go through `host-tdd` with a failing test first.
- `review-panel` ranks findings raised independently by several models higher.

## 14. Release criteria

`tools/gates/gate.sh release` plus the `release-gate` skill:
- every requirement traced to a passing test or inspection (`check_spec.py --strict`);
- coverage ≥ thresholds, mutation score ≥ 80 %, fuzzing clean for the configured time;
- target functional, fault-injection and soak evidence for this commit;
- no open ACT finding from the review panel;
- production configuration checked (watchdog, brownout, logs, version string, update and rollback).

## 15. Try it

```bash
cd examples/frame-parser/test/host
cmake --preset host && cmake --build --preset host && ctest --preset host   # unit + property, ASan/UBSan
fuzz/run_fuzz.sh 30                                                          # libFuzzer
cd ../.. && python3 ../../template/tools/test/mutate.py --src core/frame.c --src core/timeutil.c \
  --build "cd test/host && cmake --build --preset host" --test "cd test/host && ctest --preset host"
```
