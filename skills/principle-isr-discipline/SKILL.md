---
name: principle-isr-discipline
description: Rules for interrupt service routines and interrupt-context callbacks (GPIO, timers, serial, DMA, SDK callbacks that run in interrupt context), with or without an RTOS. Load when writing or changing an ISR.
---
# An ISR records the event and leaves

The ISR captures the minimum (timestamp, register value), hands it to a task and returns. Processing happens in the task.

```c
/* API names are placeholders: use the interrupt-safe calls of your RTOS, cited from its docs. */
static void on_edge_isr(void *arg)
{
    const edge_evt_t evt = {.t_us = timer_now_us(), .pin = (uint32_t)(uintptr_t)arg};
    if (!rtos_queue_send_from_isr(s_edge_q, &evt)) {
        s_edge_overflows++; /* overflow policy: count and drop */
    }
    rtos_yield_from_isr_if_needed();
}
```

- Use only the RTOS calls documented as interrupt-safe; never block, delay, take a mutex, log, print or allocate.
- One event without data: a task notification or semaphore is cheaper than a queue, where the RTOS offers it.
- Data shared with an ISR: `volatile` for visibility; critical section or atomics for read-modify-write.
- If the platform disables code execution from external memory during flash operations, the ISR and everything it calls must live in RAM (check the reference manual and SDK docs; cite them).
- SDK callbacks that run in interrupt context follow the same rules; the SDK documentation states which ones do.
- Interrupt priorities are documented in `30-architecture.md`, including the RTOS port's limit for interrupts that call RTOS functions.
- Duration is measured, not assumed: debug GPIO around the ISR and a logic analyser, or the cycle counter.
