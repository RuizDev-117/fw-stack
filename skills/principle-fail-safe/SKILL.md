---
name: principle-fail-safe
description: Firmware behaviour under faults - safe state, watchdogs, brownout, power loss during writes, assertions in production, boot and update robustness. Load when handling faults, watchdogs, power, persistent storage, boot or firmware updates.
---
# On any fault, reach a defined safe state

- **Safe state is defined per output** in section 8 of `brief.md` (motor off, valve closed, heater off, relay de-energised) and reachable from any context in bounded time.
- **Watchdogs:** hardware watchdog always on in production. Each critical task proves liveness (task watchdog or a supervisor with per-task check-in); a stuck task causes a reset, not a silently degraded system.
- **Assertions:** in production, a failed assertion records cause and location in memory that survives reset, drives outputs to safe state and resets. It never hangs.
- **Reset cause:** read and log at boot from the source the reference manual documents; count consecutive abnormal resets and enter a degraded or safe mode after N.
- **Brownout:** detector enabled at the minimum supply voltage in the brief; no persistent writes below it.
- **Persistent data:** writes are atomic (double buffer + CRC + sequence number, or a journaled store). Power loss at any byte leaves either the old or the new value, never garbage. Test it (`verify-on-target`, fault injection).
- **Inputs:** sensor values range-checked; stuck, out-of-range or missing readings are detected and handled as faults.
- **Boot:** deterministic order documented in `architecture.md`; outputs in safe state before any task starts, including the pin states during reset recorded in the brief.
- **Updates:** image verified before boot; rollback to the previous image when the new one fails its self-test.
