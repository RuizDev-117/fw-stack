# 40 · Resources

Numbers live in `budget.toml`; `tools/spec/check_spec.py` verifies totals, margins and CPU load.
This file records how each number was obtained and what happens when a budget is exceeded.

## Memory strategy
TODO: static allocation plan, pools and their sizes, what (if anything) allocates at init, heap reserved for the SDK.

## Persistent storage
| Data | Location (storage key / flash region) | Size | Write rate | Endurance over lifetime | Atomicity method |
|---|---|---|---|---|---|
| TODO | | | | | |

## Timing budgets
| Chain (input → output) | Budget | Measured | Method |
|---|---|---|---|
| TODO | ms | | logic analyser / cycle counter |

## Power budget
| Mode | Current | Duration / duty | Measured |
|---|---|---|---|
| TODO | mA | | |
