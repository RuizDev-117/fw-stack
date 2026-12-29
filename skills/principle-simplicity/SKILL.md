---
name: principle-simplicity
description: Keep firmware as simple as the problem allows - no speculative abstraction, generality or layers; complexity limits per function. Load when designing anything, adding an abstraction, layer, framework, generic mechanism or configuration option.
---
# The simplest design that meets the spec wins

Firmware is maintained for years by people who did not write it. Every abstraction is a cost paid on every read.

## Rules
1. **Solve the requirement in front of you.** No feature, option or hook "for later". `YAGNI` applies doubly to firmware: unused code still costs flash and review time.
2. **No abstraction without a second real user.** One sensor needs a driver, not a sensor framework. Extract the common interface when the second one exists, not before.
3. **Prefer data over code.** A `static const` table (pin map, state transitions, command dispatch) beats a chain of `if` and beats a plugin system.
4. **Prefer plain functions and structs.** In C++: no inheritance hierarchies for a single implementation, no templates where a function works, no design patterns by name.
5. **One way to do each thing.** One logging macro, one error type per layer, one way to create tasks.
6. **Limits** (enforced by `lint.sh`, values in `fw.env`): cyclomatic complexity ≤ 10, ≤ 60 lines and ≤ 5 parameters per function, nesting ≤ 3. Exceeding one means split by responsibility.
7. **Readable beats clever.** No bit tricks, macro metaprogramming or pointer arithmetic where a clear expression exists, unless measurements show the clear version misses a timing budget; then document the measurement.

## Test before adding complexity
Answer in the PR description and the decision trail:
- Which requirement needs it? (REQ ID)
- What is the simplest alternative, and why does it fail that requirement?
- Who deletes it if the requirement goes away?

If the answers are weak, write the simple version.

## Simple is not naive
Simplicity never removes error handling, bounds checks on external input, timeouts or safe-state handling. Those are requirements, not complexity.
