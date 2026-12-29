---
name: principle-c-cpp
description: Production C11 and embedded C++17 rules for firmware - types, integer safety, undefined behaviour, memory, const-correctness, headers, allowed C++ subset, compiler warnings. Load when writing or reviewing any C or C++ code.
---
# Production C / C++ for firmware

Based on the intent of MISRA C:2012, CERT C and the C++ Core Guidelines, reduced to what prevents real field failures.

## Types and integers
- Fixed-width types (`uint8_t`, `int32_t`) for registers, wire data and anything with a defined size; `size_t` for sizes and indices; `bool` for truth values.
- No implicit narrowing or sign changes: `-Wconversion -Wsign-conversion` are errors. Cast explicitly and only after a range check.
- Integer promotion: `uint8_t`/`uint16_t` operands become `int`. Shift and mix them through `uint32_t` explicitly.
- Unsigned arithmetic for tick counters and wrap-safe differences (`now - start >= timeout`), never `now > deadline`.
- Check for overflow before size arithmetic on external values: `if (len > cap - offset) error;`.
- Floating point only where the FPU and timing budget allow; never in ISRs unless the port saves FPU context. No `==` on floats.

## Undefined behaviour is a defect
- No signed overflow, shift by ≥ width, unaligned access through casts, strict-aliasing violations (use `memcpy` to reinterpret bytes), reading uninitialised variables, out-of-bounds pointers.
- Host tests run under UBSan and ASan to catch these (`test/host` presets).

## Memory
- No heap after initialisation. Static allocation or fixed pools sized in `budget.toml`.
- Every array access with external index is bounds-checked. Prefer passing `(ptr, len)` pairs; never trust a length field from the wire.
- No variable-length arrays; no recursion (stack is unbounded otherwise).
- `memcpy`/`memset` sizes from `sizeof(object)`, not repeated literals.

## Const, scope, linkage
- `const` on every read-only parameter, pointer target and table. `static const` tables live in flash.
- `static` on every file-local function and variable. One definition of each global, declared `extern` in one header.
- Minimal headers: include what you use; include guards or `#pragma once`; no definitions in headers except `static inline` and constants.
- `volatile` only for hardware registers and data shared with ISRs. It does not provide atomicity.

## Control flow
- Exhaustive `switch` on enums without `default` (`-Wswitch-enum` catches new cases); handle "impossible" values after the switch.
- One clear exit path for cleanup (`goto cleanup` is acceptable in C for that purpose only).
- No assignments inside conditions; braces on every block.

## C++ subset (when the project uses C++)
- Allowed: classes without virtual where one implementation exists, RAII for locks and peripherals, `constexpr`, `enum class`, `std::array`, `std::span`-like views, `std::optional`, templates for zero-cost type safety.
- Forbidden: exceptions and RTTI (`-fno-exceptions -fno-rtti`), heap-allocating containers (`std::vector`, `std::string`, `std::function`) after init, `iostream`, virtual calls in ISRs, static objects with non-trivial constructors whose order matters.
- No C-style casts (`-Wold-style-cast`); use `static_cast`, `reinterpret_cast` only for register addresses.

## Toolchain
- Same strict warning set on target and host (`test/host/cmake/warnings.cmake`), with `-Werror`.
- `clang-tidy` and `cppcheck` clean (`tools/gates/lint.sh`); justify every suppression inline: `/* NOLINT(check): reason */`.
- Build with optimisation and debug info for release; compare binary size per change.
