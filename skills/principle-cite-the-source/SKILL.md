---
name: principle-cite-the-source
description: Hardware and platform facts (pins, strapping, registers, timing, electrical limits, errata, memory map, RTOS and SDK behaviour, programming-tool operations) come only from documents in docs/reference or from the user, and every use cites its source. Load before writing or reviewing anything that depends on the MCU, the board, external parts, the SDK, the RTOS or the programming tools.
---
# Hardware facts come from documents, not from memory

A model's recollection of a datasheet is a guess: revisions, package variants and errata change the answer. The kit itself contains no hardware facts; each project supplies its own.

## Sources
- The user places datasheets, reference manuals, errata sheets, schematics, application notes, SDK/RTOS documentation and programming-tool manuals in `docs/reference/` (or links them), and lists each in `docs/reference/INDEX.md` with an ID.
- Only those documents and explicit statements from the user count as sources.

## Rules
1. **Look it up.** Before using a hardware or platform fact, find it in a listed document. If it is not there, ask the user for the document or the fact. Never fill the gap from memory, however confident.
2. **Cite it** where it is used, as `[<doc-id> §<section or table>]`:
   - spec files and `pins.toml` / `budget.toml` (`source` fields);
   - code comments for hardware values: `/* [DS1 §7.2] tSU >= 100 ns before clock edge */`;
   - guard and check rules in `.agents/guard.conf` and `.agents/checks.conf`;
   - decision trail rows (`evidence` column).
3. **Revision and errata win.** Prefer the latest revision listed; an erratum overrides the datasheet. If two sources conflict, stop and ask.
4. **Board over chip.** The schematic decides what a pin is connected to; the chip datasheet decides what the pin can do. Both are needed for a pin assignment.
5. **Unknown is a valid answer.** Record it as an open item in the spec and in the trail; do not design around a guessed value.

## Enforcement
`tools/spec/check_spec.py` rejects citations to IDs missing from `docs/reference/INDEX.md`, and in `--strict` mode requires a `source` for the MCU data in `pins.toml` and at least one rule in `.agents/guard.conf`.
