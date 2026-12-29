# Example: frame-parser

A small `core/` module (serial frame codec + wrap-safe tick arithmetic) used to demonstrate every testing layer of fw-stack. It contains no SDK code, so it runs anywhere.

| Layer | File | Result |
|---|---|---|
| Spec + traceability | `docs/spec/` | `check_spec.py --strict`: 0 errors |
| Unit tests | `test/host/unit/test_frame.c`, `test_timeutil.c` | 13 tests, ASan + UBSan |
| Property tests | `test/host/unit/test_frame_props.c` | 3 properties × 20 000 inputs |
| Fuzzing | `test/host/fuzz/fuzz_frame_decode.c` | ~1.8 M inputs in 20 s, invariants hold |
| Coverage | gcovr | 98 % lines, 93 % branches of `core/` (90 % before the mutation-driven tests) |
| Mutation | `tools/test/mutate.py` | 91.8 % → 98.2 % after fixing the gaps it found |
| Static | clang-tidy, cppcheck, lizard, clang-format | clean |
| Sources | `docs/reference/INDEX.md` | pin data and guard rule cite listed documents (fictitious part) |

## Run

```bash
cd test/host
cmake --preset host && cmake --build --preset host && ctest --preset host
fuzz/run_fuzz.sh 30
cmake --preset coverage && cmake --build --preset coverage && ctest --preset coverage
gcovr -r ../.. --filter '../../core/' build/coverage
cd ../..
python3 ../../template/tools/test/mutate.py --src core/frame.c --src core/timeutil.c \
  --build "cd test/host && cmake --build --preset host" --test "cd test/host && ctest --preset host"
python3 ../../template/tools/spec/check_spec.py --strict
```

## What the layers found while writing it

1. **Compiler** (`-Wconversion`): implicit `int` promotion in the CRC shift.
2. **Complexity limit** (lizard, clang-tidy): the first decoder had complexity 14 and nesting 4; split into one helper per state.
3. **Mutation testing** at 90 % branch coverage:
   - no test started from an uninitialised decoder (passed only because static memory is zeroed);
   - no test checked recovery after a length error (the decoder could stay stuck);
   - a redundant assignment (removed);
   - an untested recovery path for corrupted state (test added).
4. **Spec checker**, on deliberately wrong pin assignments of the fictitious part: a boot-mode pin driven without justification, a reserved pin used, a pin assigned twice, an output without a boot state, plus a citation to a document missing from the index.
