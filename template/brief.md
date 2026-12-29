# Firmware brief

Status: draft

<!--
This is the only file you need to fill in. Write it yourself, or run /fw-start and answer the
questions: the agent writes your answers here. Everything else is derived from it.

- Replace each TODO. Write `none` when something does not apply. Leave TODO when you do not know yet.
- Keep the headings and table columns: tools/spec/check_spec.py reads them.
- Cite hardware facts as [<document ID> §<section>], with the ID from section 9.
- Set `Status: approved` when it is right. No firmware is generated before that.
-->

## 1. Product
| Field | Value |
|---|---|
| What it does | TODO |
| Where it works (temperature, humidity, electrical noise) | TODO |
| Expected life and daily use | TODO |
| Standards or certification | TODO |
| Worst result of a firmware fault | TODO |

## 2. Requirements
One behaviour per row, testable: a number, a limit or a condition. ID: `REQ-<AREA>-<NNN>`.

| ID | Requirement |
|---|---|
| REQ-SYS-001 | TODO |

## 3. Platform
| Field | Value | Source |
|---|---|---|
| MCU or module (full part number) | TODO | |
| Board (name, revision) | TODO | |
| SDK and exact version | TODO | |
| Build command | TODO | |
| RTOS or bare metal | TODO | |
| Programmer / debugger and port | TODO | |
| Field update method | TODO | |

## 4. Power
| Field | Value | Source |
|---|---|---|
| Supply (type, nominal, minimum, maximum) | TODO | |
| Rails, and which ones firmware switches | TODO | |
| Consumption or battery-life target | TODO | |
| Sleep and wake-up sources | TODO | |

## 5. Pins
Limits of this MCU and board. List every pin, separated by commas, named as in the table below.
No ranges or comments: `P1, P2, P3`, not `P1-P3`. Write `none` if a limit has no pins.

| Limit | Pins | Source |
|---|---|---|
| Reserved (memory, debug, crystal, on-board use) | TODO | |
| Boot-mode (sampled at reset) | TODO | |
| Input-only | TODO | |

One row per used pin, named as in the datasheet. Dir: `in`, `out`, `io`, `analog`, `power`.
State at reset: level during reset and why it is safe (required for `out` and `io`).
Notes: `boot-ok: <reason>` to use a boot-mode pin; `shared` when two rows use the same pin on purpose.

| Pin | Signal | Dir | Connects to | Pull | State at reset | Notes |
|---|---|---|---|---|---|---|
| TODO | TODO | TODO | TODO | TODO | TODO | |

## 6. Components
Everything firmware talks to or controls. Scaling factors (dividers, gains, sensor constants) go in Notes.

| Ref | Part number | Interface | Address / select | Source | Notes |
|---|---|---|---|---|---|
| TODO | TODO | TODO | TODO | | |

## 7. Interfaces
Buses, links and radios. Signals: names from section 5, separated by commas, or `none`.

| Interface | Signals | Speed | Data and format | When data is missing or wrong |
|---|---|---|---|---|
| TODO | TODO | TODO | TODO | TODO |

## 8. Safe state
What each output must do on a fault, at reset and with power too low.

| Output | Safe value | Maximum time to reach it |
|---|---|---|
| TODO | TODO | TODO |

## 9. Documents
Files go in `docs/reference/`. Short IDs: `DS1`, `RM1`, `ER1`, `SCH1`, `SDK1`, `RTOS1`, `TOOL1`.

| ID | Document | Revision | File or link |
|---|---|---|---|
| TODO | | | |

## 10. Limits and preferences
| Field | Value |
|---|---|
| Out of scope | TODO |
| Existing code to reuse | TODO |
| Security (secure boot, flash encryption, debug port lock) | TODO |
| Other constraints (cost, memory, deadlines) | TODO |
