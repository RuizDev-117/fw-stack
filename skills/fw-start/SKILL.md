---
name: fw-start
description: Start a firmware project from its brief - complete brief.md with the developer, check it against the schematic and datasheets, derive the design, and generate a skeleton that builds. Use at project start, when the user has a board or a schematic and wants firmware, when brief.md is missing, incomplete or not approved, or after brief.md changes.
---
# fw-start

`brief.md` holds what the developer knows and decides. `docs/spec/` holds the design you derive from it. Each fact lives in one of them, never in both.

## 1. Read
Read `brief.md` and run `python3 tools/spec/check_spec.py`: it lists the sections that still have `TODO` and any conflict. If the user described the hardware in the chat or in another document, move those facts into the brief first.

## 2. Complete the brief
- Ask only for what is still `TODO`, grouped by section, at most four questions at a time, in the order of the file. Accept short answers and pasted tables.
- Write each answer into `brief.md` at once, so nothing is lost if the session ends.
- Never fill a hardware value yourself. Look it up in a listed document and cite it (`principle-cite-the-source`), or ask. "I do not know yet" stays `TODO`.
- Turn wishes into testable requirements and show the wording: "fast" becomes a number the user confirms.
- Pin limits (section 5) come from the MCU and board documents: find them, cite them, let the user confirm.

## 3. Cross-check
Compare the brief with the documents. Report differences; do not correct the brief on your own.
| Check | Against |
|---|---|
| Every pin and what it connects to | schematic |
| Pin can do its function; boot-mode and input-only limits | MCU datasheet, errata |
| Logic levels, pull-ups, bus addresses and speeds | component datasheets |
| Outputs are safe during reset | schematic + MCU datasheet |
| Interfaces and sleep modes can work together; targets are reachable | reference manual, SDK docs |

A schematic read from an image or PDF can be misread: list the pins you could not confirm and ask.

## 4. Approve
Show one page: what the product does, pins and components, open conflicts, risks. When the user agrees, set `Status: approved`. **Stop here until they do.**

## 5. Design
Fill `docs/spec/` with the simplest design that meets the brief (`principle-simplicity`):
`architecture.md`, `budget.toml` (estimates), `reliability.md`, `verification.md` (every requirement → method and pass criterion). A decision with real alternatives goes to `arena`.
From the platform documents, with citations: commands in `.agents/fw.env`; irreversible tool operations in `.agents/guard.conf`; forbidden SDK/RTOS constructs in `.agents/checks.conf`; SDK error types in `.clang-tidy`; vendor folders in `Doxyfile`.

## 6. Skeleton
Generate only this. Component drivers and features come later, one `fw-mode` task each.
- the SDK's minimal project, at the version in the brief;
- `platform/pins.h`: one line per signal of the pin table, value as the SDK expects it, pin name in the comment: `#define PIN_<SIGNAL> <value> ///< <pin>, <direction>, <use>`. `check_spec.py` compares it with the brief;
- `app/`: boot sequence of `architecture.md`: outputs to safe state first, then watchdog, reset cause and firmware version in the log;
- `core/`: the first requirement that needs no hardware, with its test (`host-tdd`).

Done when `tools/gates/gate.sh full` passes with `BUILD_CMD` set. If the SDK is not installed, say so: the build is not verified.

## 7. Hand over
List what was generated, what is an estimate, what is not verified, and the next `fw-mode` tasks in order: first one per component to bring up the board, then one per requirement.

## When the brief changes
Set `Status: draft`, repeat from step 3 for the affected sections, and list the spec and code the change touches before editing them. `docs/spec/` and code never contradict an approved brief.
