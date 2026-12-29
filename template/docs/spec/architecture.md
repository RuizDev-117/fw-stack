# Architecture

Derived from `brief.md` by `/fw-start`. Holds design decisions only; do not repeat facts from the brief.

## Components
| Component | Layer (platform/core/app) | Responsibility | Depends on |
|---|---|---|---|
| TODO | | | |

## Tasks
Stacks, periods and execution times go in `budget.toml`.
| Task | Purpose | Trigger | Owns | Feeds watchdog |
|---|---|---|---|---|
| TODO | | | | |

## Interrupts
| Source | Priority | Handler work | Hands off to |
|---|---|---|---|
| TODO | | | |

## Queues and shared data
| Channel | From → to | Type | Depth | When full |
|---|---|---|---|---|
| TODO | | | | |

## State machines
TODO: one table per machine: state × event → next state, action. Invalid events → explicit error.

## Protocols
TODO: per interface of the brief: framing, integrity check, timeouts, retries, versioning.

## Boot sequence
1. Outputs to safe state.
2. TODO

## Memory, storage and clocks
TODO: static allocation plan, persistent data (location, write rate vs endurance, atomicity), clock settings that affect timing.

## Generated files
TODO: files produced by the SDK or vendor tools that must not be edited.

## Derived requirements
Requirements the design adds to the brief.
- **REQ-ARC-001**: TODO
