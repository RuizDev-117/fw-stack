---
name: simplify
description: Clean a firmware diff before review - remove dead code, narrative comments, needless abstraction and generality, imprecise types, magic numbers and deep nesting, without changing behaviour. Use when a feature is finished, before a PR, or when code feels harder than the problem.
---
# simplify

Scope: lines changed against the base branch (`git diff <base>...HEAD`). Do not refactor untouched code.

## Remove
1. Abstractions with one user: interfaces, function-pointer tables, factories, generic containers, "manager" layers. Inline them (`principle-simplicity`).
2. Configuration and options nobody asked for; parameters always passed the same value.
3. Dead code: unused functions, `#if 0`, commented-out code, unused includes and parameters.
4. Defensive checks on internal paths the caller already guarantees (keep them on public APIs and external input).
5. Narrative comments, history comments, Doxygen in `.c`/`.cpp` (`principle-doxygen-headers`).

## Tighten
6. Types: `size_t` for sizes, fixed-width for registers and wire data, `enum` instead of several `bool` encoding one state.
7. Magic numbers → named constants with unit and datasheet source.
8. Nesting > 3 → early returns or one cleanup label.
9. Functions over the limits (`MAX_CCN`, `MAX_FN_LINES`, `MAX_PARAMS` in `fw.env`) → split by responsibility, one helper per state or step.
10. `const` on read-only parameters and tables (`static const` keeps them in flash); `static` on file-local functions.

## Verify
- `tools/gates/gate.sh quick` green; `SIZE_CMD` before/after: simplification must not grow the binary.
- Report in 1-3 sentences: what was removed, size delta.
