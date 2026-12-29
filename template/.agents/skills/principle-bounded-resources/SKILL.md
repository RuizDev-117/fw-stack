---
name: principle-bounded-resources
description: Every firmware resource (task, stack, queue, buffer, timer, wait, retry, memory, flash writes) has an explicit size, time limit and exhaustion policy. Load when creating a task, queue, buffer or timer, or allocating memory.
---
# Every resource is bounded and its exhaustion has a policy

| Resource | Must be stated (code, `budget.toml` or spec) |
|---|---|
| Task | Stack measured (minimum free + ≥ 25 % margin), priority and why, core, period or trigger, watchdog membership |
| Queue | Depth = producer rate × worst consumer latency (+ margin); policy when full |
| Buffer | Maximum input size; behaviour on larger input |
| Blocking wait | Timeout in ms and action on expiry |
| Retry | Maximum attempts, backoff, final action |
| Memory | Allocated only at init; pools sized; minimum free memory measured on target |
| Flash writes | Write frequency vs endurance from the datasheet over product lifetime; wear levelling |

- Prefer static creation of tasks, queues and buffers where the RTOS offers it: failures appear at link time, not in the field.
- Valid full-queue policies: drop newest and count, overwrite oldest, block with timeout. "It never fills" is not a policy.
- Counters that can overflow (event counts, uptime) use widths that cannot overflow in the product lifetime, or saturate.
- Measure on target and record values in `budget.toml`; `check_spec.py` verifies totals and margins.
