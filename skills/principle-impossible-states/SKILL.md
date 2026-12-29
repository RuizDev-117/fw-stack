---
name: principle-impossible-states
description: Model firmware state (device modes, state machines, flags, operation results) so invalid combinations cannot be represented. Load when designing or changing any state.
---
# Invalid states must not be representable

Wrong: four `bool` (`connected`, `connecting`, `error`, `idle`) allow 16 combinations; 4 are valid.

Right:
```c
typedef enum { LINK_IDLE, LINK_CONNECTING, LINK_UP, LINK_FAULT } link_state_t;

typedef struct {
    link_state_t state;
    union { /* valid only in the matching state */
        struct { uint32_t attempt; } connecting;
        struct { int8_t rssi_dbm; } up;
        struct { int cause; } fault;
    };
} link_t;
```

- One `enum` per state axis. A `bool` only when the axis has exactly two independent values.
- Exhaustive `switch` without `default`, compiled with `-Wswitch-enum -Werror`: a new state forces every switch to handle it.
- Transitions in one function (`link_on_event(link_t *, link_event_t)`) that checks a transition table and rejects invalid events with an error. No other code assigns `state`.
- One owner (one task). Other contexts send events through a queue.
- After the `switch`, handle values outside the enum (RAM corruption, uninitialised memory): reset to a defined state and report.
- C++: `enum class`; `std::variant` when each state carries different data.
