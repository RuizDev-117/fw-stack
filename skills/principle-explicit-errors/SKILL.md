---
name: principle-explicit-errors
description: Firmware error handling - every error code is checked, propagated or deliberately ignored; component init is all-or-nothing; hardware faults lead to a defined state. Load when calling SDK or driver APIs, or designing a public API.
---
# No error is dropped silently

- Functions that can fail return an error code; results go out through pointers.
- At every call site, one explicit action:
  1. **Propagate:** return the error, mapped to the caller's error type.
  2. **Clean up and propagate:** one `cleanup:` label that releases in reverse order.
  3. **Ignore deliberately:** `(void)x; /* reason */`
- Public functions returning errors carry `__attribute__((warn_unused_result))`. Add the SDK's error types to `bugprone-unused-return-value.CheckedReturnTypes` in `.clang-tidy` during `fw-start`.
- SDK macros or calls that abort the system on error: only where no recovery exists (early init). Never on runtime paths driven by external input. List them in `.agents/checks.conf` for the paths where they are forbidden.
- Component init is all-or-nothing: on failure midway, undo what was initialised and return the error.
- Map errors at layer boundaries: `platform/` converts SDK codes to the component's own `enum`; `app/` never sees SDK error types.
- Every error log carries the component tag, the operation and the code. No log flooding: rate-limit repeated errors.
