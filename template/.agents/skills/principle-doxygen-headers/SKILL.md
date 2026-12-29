---
name: principle-doxygen-headers
description: Documentation and comment rules for firmware C/C++ - Doxygen only in public headers, short and technical; implementation files carry only one-line comments for hardware references and non-obvious reasons. Load when writing or changing a header, writing comments, or reviewing documentation.
---
# Documentation is Doxygen, in headers only

The header is the component's contract; the `.c` is its implementation. Document the contract.

## Headers (`.h` / `.hpp`)
Every public symbol has a Doxygen block. Allowed tags, in this order:

| Tag | Content | Required |
|---|---|---|
| `@file` + `@brief` | One line: what the component does | once per file |
| `@brief` | One line, present tense: what it does, not how | yes |
| `@param[in\|out\|in,out]` | Meaning, **unit**, valid range | every parameter |
| `@retval` | One line per error code returned | if it returns errors |
| `@return` | Value and unit, when not an error code | if applicable |
| `@pre` | What must hold before calling | if applicable |
| `@note` | Call context: `Task context only` / `ISR-safe` / `Not reentrant` / blocking time | yes |
| `///<` | Struct fields, enum values, `#define`: meaning + unit | yes |

See `example.h` in this folder.

## Style
- Technical and minimal: delete any line that adds nothing the prototype does not already say.
- Do not restate the name (`@brief Initialises the ADC` on `adc_init` adds nothing; `@brief Configures ADC1 in continuous mode with DMA` does).
- Units always: `ms`, `us`, `mV`, `Hz`, `bytes`.
- No `@author`, `@date`, `@version`, change history: that is git's job.
- No `@details` unless a technical constraint does not fit in `@note`.
- English throughout.

## Implementation (`.c` / `.cpp`)
- **No Doxygen blocks** (`/** */`, `///`, `@brief`). File-local `static` functions are not documented.
- Only one-line `/* */` comments for what code cannot express:
  - source of a hardware value, cited per `principle-cite-the-source`: `/* [RM1 §<section>] <value range> */`
  - timing or ordering constraint: `/* [DS1 §<table>] <setup time> before <edge> */`
  - erratum workaround: `/* [ER1 §<erratum id>] <workaround> */`
  - the reason for a non-obvious decision, in one line
  - justified exceptions: `/* NOLINT(alloc): pool created at init */`
- Delete: narration of code, history, commented-out code, comments that contradict the code.

## Enforcement
- `DOC_CMD` builds docs from headers only and fails on any undocumented public symbol (`Doxyfile`).
- `tools/gates/check_file.sh` rejects Doxygen in `.c`/`.cpp` files.
