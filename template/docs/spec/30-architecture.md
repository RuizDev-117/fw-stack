# 30 · Architecture

## Layers and components
| Component | Layer (platform/core/app) | Responsibility | Depends on |
|---|---|---|---|
| TODO | | | |

## Tasks
Numbers for stacks, periods and WCET go in `budget.toml` (machine-checked).
| Task | Purpose | Trigger | Owns | Feeds watchdog |
|---|---|---|---|---|
| TODO | | period / event | resources it owns | yes/no |

## Interrupts
| Source | Priority | Handler work | Hands off to |
|---|---|---|---|
| TODO | | | |

## Inter-task communication
| Channel | Producer → consumer | Type | Depth | Full policy |
|---|---|---|---|---|
| TODO | | queue / notification / stream buffer | | drop+count / overwrite / block N ms |

## State machines
TODO: one table per machine: state × event → next state, action. Invalid events → explicit error.

## Boot sequence
1. Outputs to safe state.
2. TODO

## Error propagation
TODO: how errors travel from platform to app, what is logged, what triggers safe state.

## Requirements
- **REQ-ARC-001**: TODO
