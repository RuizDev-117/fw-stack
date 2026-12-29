---
name: host-tdd
description: Test-driven development of hardware-independent firmware logic on the PC (Unity, CMake presets, AddressSanitizer, UBSan). Use when implementing logic in core/, or to reproduce a bug with a failing test before fixing it.
---
# host-tdd

## What belongs on the host
Parsers, protocol codecs, state machines, filters, controllers (PID), ring buffers, schedulers, configuration validation, unit conversions, time arithmetic. Anything that reads registers, depends on real timing or DMA goes to `verify-on-target`.

## Cycle
1. **Red:** one test expressing one behaviour, named after its requirement (`test_REQ_COM_002_crc_error`). Run `cd test/host && cmake --build --preset host && ctest --preset host`; confirm it fails for the expected reason, not a compile error.
2. **Green:** the minimum code that passes.
3. **Refactor** with the test green. Keep `principle-simplicity`.
4. Repeat. Never write several tests ahead of the implementation.

## Design for testability
- `core/` receives dependencies as parameters or as a small port struct, never calls the SDK:
  ```c
  typedef struct {
      uint32_t (*now_ms)(void);
      int (*write)(const uint8_t *buf, size_t len);
  } link_port_t;
  ```
- Tests pass fakes that record calls and can return errors on demand.
- Legacy code calling the SDK directly: wrap the call behind a port before testing; do not mock the whole SDK.

## Mandatory cases
- Boundaries: 0, 1, max, max+1; empty and full buffers.
- Every error path of every dependency (the fake returns the error).
- Malformed, truncated and oversized input for anything parsing external data.
- State machines: every valid transition and at least one invalid one per state.
- Time: arithmetic across the 32-bit tick wrap (`UINT32_MAX - n`).
- Uninitialised memory: initialise structures from `0xCD`-filled memory and verify init resets everything.

## Add properties, not only examples
When a rule holds for all inputs (round-trip, invariants, idempotence, monotonicity), write a property test that checks it over thousands of seeded random inputs. See `docs/TESTING.md` §4.
