---
name: verify-on-target
description: Prove firmware behaviour on real hardware or an emulator with captured evidence - functional, fault injection, stress and soak tests. Use when a change touches peripherals, timing, concurrency, boot, power, memory, or when a bug reproduces only on the device.
---
# verify-on-target

Host tests do not prove hardware behaviour. This skill produces evidence from the device.

## 1. Environment
- Device present on `FW_PORT` (`.agents/fw.env`)? If not, use an emulator only if the platform documentation lists one and the spec accepts it for that requirement. If neither is available, report **not verified on target**; never substitute a claim.
- External instruments (logic analyser, scope, programmable supply): when a scenario needs them, ask the user for the measurement and state exactly what to capture and the pass criterion.

## 2. One scenario per folder
```
test/target/<feature>/
├── README.md        # what is proven; requirement IDs; numeric pass criteria
├── test_<feature>.* # runner invoked by TARGET_CMD
└── fixtures/
```
Pass criteria are numbers: "reads 1650 ± 20 mV with 1.650 V applied", not "ADC works".

## 3. Scenario types
| Type | Example | Duration |
|---|---|---|
| Functional | Command → expected response, per REQ | seconds |
| Fault injection | Disconnect a sensor, short a bus line, inject corrupted frames, cut power during a persistent write, brownout ramp | per fault |
| Stress | Max input rate on every interface simultaneously, all tasks loaded | minutes |
| Soak | Normal load; log minimum free memory, task stack margins, reset count, latency | 24-72 h |
| Boot | Cold boot, warm reset, watchdog reset, reset during update; boot time | per case |

## 4. Run
Delegate execution to the `hw-verifier` subagent (Claude Code) or `roles.py run verify`, with scenario, command and pass criteria. With several devices, one run per device in the same turn. Log each run in the decision trail (`show-me-your-work`) when the work is long or multi-phase.

## 5. Minimum evidence
- Full log in `.verify/<date>-<scenario>.log`.
- No unexpected reset in the window: search for the crash and reset signatures listed in `docs/spec/60-reliability.md`.
- Minimum free memory and stack margin of every task touched, using the RTOS facilities cited in the spec.
- Timing: debug GPIO toggles + logic analyser, or the core's cycle counter per the reference manual.
- Unexpected reset: decode the fault address with the toolchain's symbol tools against the exact image flashed.

## 6. Leave the bench clean
Flash the current branch, restore configuration (persistent storage, jumpers) and record any change in the report.
