# 10 · Platform

Every row cites its source document from `docs/reference/INDEX.md` (`principle-cite-the-source`).

| Item | Decision | Why / source |
|---|---|---|
| MCU / module (exact part number, package, revision) | TODO | |
| Core(s), clock | TODO | |
| Flash / RAM available to the application | TODO | |
| SDK and pinned version | TODO | |
| Toolchain and version | TODO | |
| Build system | TODO | |
| IDE / debugger / probe | TODO | |
| RTOS or bare metal, and version | TODO | |
| Language | C11 / C++17 subset (principle-c-cpp) | |
| Bootloader and update path | TODO | |
| Generated files the agent must not edit | TODO | |

## Clock tree
TODO: sources, PLL settings, peripheral clocks that matter for timing (baud error, ADC sampling, PWM resolution).

## Programming tools and irreversible operations
TODO: tools used to flash and configure the device. Every irreversible operation is listed here with its source and mirrored as a rule in `.agents/guard.conf`.

## Forbidden constructs
TODO: SDK/RTOS constructs the code must not use (infinite waits, aborting error macros on runtime paths, blocking calls in interrupt context), each mirrored as a rule in `.agents/checks.conf`.

## Reproducible build
TODO: how a clean machine builds a bit-identical image (container image, lock file, SDK commit).
