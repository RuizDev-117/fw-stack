#!/usr/bin/env python3
"""Mutation testing for C/C++ sources: measures whether the tests detect real bugs.

Each mutant introduces one small bug (flipped comparison, swapped logic operator,
off-by-one, deleted statement, inverted boolean return). The test suite must fail
for every mutant. A mutant that SURVIVES marks behaviour that no test checks.

Usage:
  tools/test/mutate.py --src core/module.c [--src core/other.c] \
      --build "cd test/host && cmake --build --preset host" \
      --test  "cd test/host && ctest --preset host" \
      [--min-score 80] [--timeout 120] [--max 0]

Exit code: 0 when score >= --min-score, 1 otherwise, 2 on usage or setup errors.
Requires a host build that already passes (run it once before mutating).
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import signal
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

# (name, pattern, replacement). Patterns avoid shifts, arrows and compound operators.
OPERATORS: list[tuple[str, str, str]] = [
    ("eq->ne", r"==", "!="),
    ("ne->eq", r"!=", "=="),
    ("le->lt", r"<=", "<"),
    ("ge->gt", r">=", ">"),
    ("lt->le", r"(?<![<\-])<(?![<=])", "<="),
    ("gt->ge", r"(?<![>\-])>(?![>=])", ">="),
    ("and->or", r"&&", "||"),
    ("or->and", r"\|\|", "&&"),
    ("plus->minus", r"(?<![+\w\"'])\+(?![+=])", "-"),
    ("minus->plus", r"(?<![\-\w\"'(,=])\s-\s", " + "),
    ("true->false", r"\breturn\s+true\b", "return false"),
    ("false->true", r"\breturn\s+false\b", "return true"),
    ("off-by-one", r"\b(\d+)U?\b(?=\s*[;)\]])", None),  # replacement computed: n -> n+1
]

DECLARATION = re.compile(r"^\s*(static\s+|const\s+|volatile\s+)*[A-Za-z_]\w*(\s*\*)*\s+\**[A-Za-z_]\w*\s*(=|;|\[)")
STATEMENT = re.compile(r"^\s*[A-Za-z_][\w.\->\[\]]*\s*(=[^=]|\+=|-=|\|=|&=|\^=|\+\+|--|\()[^;{}]*;\s*$")


@dataclass
class Mutant:
    path: Path
    line_no: int
    op: str
    original: str
    mutated: str


def code_part(line: str) -> str:
    """Line without trailing comments (string literals are rare in firmware logic)."""
    for marker in ("//", "/*"):
        idx = line.find(marker)
        if idx >= 0:
            line = line[:idx]
    return line


def generate(path: Path) -> list[Mutant]:
    mutants: list[Mutant] = []
    in_block_comment = False
    for no, line in enumerate(path.read_text().splitlines(keepends=True), start=1):
        stripped = line.strip()
        if in_block_comment:
            if "*/" in stripped:
                in_block_comment = False
            continue
        if stripped.startswith("/*"):
            in_block_comment = "*/" not in stripped
            continue
        if not stripped or stripped.startswith(("#", "//", "*")):
            continue
        code = code_part(line)
        tail = line[len(code):]

        for name, pattern, repl in OPERATORS:
            for m in re.finditer(pattern, code):
                new = str(int(m.group(1)) + 1) if repl is None else repl
                mutated = code[: m.start()] + new + code[m.end():] + tail
                mutants.append(Mutant(path, no, name, line, mutated))

        if STATEMENT.match(code) and not DECLARATION.match(code) and "return" not in code:
            indent = line[: len(line) - len(line.lstrip())]
            mutants.append(Mutant(path, no, "delete-stmt", line, f"{indent}/* mutant: deleted */\n"))
    return mutants


def run(cmd: str, timeout: int) -> int:
    try:
        return subprocess.run(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        return 124


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", action="append", required=True, help="source file to mutate (repeatable)")
    ap.add_argument("--build", required=True, help="incremental build command")
    ap.add_argument("--test", required=True, help="test command; non-zero exit = mutant killed")
    ap.add_argument("--min-score", type=float, default=80.0, help="minimum mutation score, percent")
    ap.add_argument("--timeout", type=int, default=120, help="seconds per test run (hang = killed)")
    ap.add_argument("--max", type=int, default=0, help="limit number of mutants (0 = all)")
    args = ap.parse_args()

    paths = [Path(p) for p in args.src]
    for p in paths:
        if not p.is_file():
            print(f"not found: {p}", file=sys.stderr)
            return 2
        if p.with_suffix(p.suffix + ".mutbak").exists():
            print(f"{p}.mutbak exists: an earlier run was killed and {p} may still hold a mutant.\n"
                  f"Restore it (mv {p}.mutbak {p}) and run again.", file=sys.stderr)
            return 2

    if run(args.build, args.timeout * 5) != 0 or run(args.test, args.timeout) != 0:
        print("baseline build/tests fail; fix them before mutation testing", file=sys.stderr)
        return 2

    backups = {p: p.with_suffix(p.suffix + ".mutbak") for p in paths}
    for p, b in backups.items():
        shutil.copy2(p, b)

    def restore() -> None:
        # copyfile (not copy2/move): the restored file must get a NEW mtime, otherwise
        # the build system keeps the object compiled from the last mutant.
        for p, b in backups.items():
            if b.exists():
                shutil.copyfile(b, p)
                b.unlink()

    def on_signal(signum: int, _: object) -> None:
        restore()
        os._exit(128 + signum)

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):   # SIGTERM: gate timeout
        signal.signal(sig, on_signal)

    mutants = [m for p in paths for m in generate(p)]
    if args.max:
        mutants = mutants[: args.max]
    killed, survived, invalid = 0, [], 0
    try:
        for i, m in enumerate(mutants, start=1):
            lines = backups[m.path].read_text().splitlines(keepends=True)
            lines[m.line_no - 1] = m.mutated
            m.path.write_text("".join(lines))
            if run(args.build, args.timeout * 5) != 0:
                invalid += 1
                status = "invalid"
            elif run(args.test, args.timeout) != 0:
                killed += 1
                status = "killed"
            else:
                survived.append(m)
                status = "SURVIVED"
            print(f"[{i}/{len(mutants)}] {status:8} {m.path}:{m.line_no} {m.op}", flush=True)
            shutil.copyfile(backups[m.path], m.path)
    finally:
        restore()
        if run(args.build, args.timeout * 5) != 0 or run(args.test, args.timeout) != 0:
            print("ERROR: tests fail after restoring sources; check the working tree", file=sys.stderr)
            return 2

    valid = killed + len(survived)
    score = 100.0 * killed / valid if valid else 100.0
    print(f"\nmutants: {len(mutants)}  killed: {killed}  survived: {len(survived)}  invalid: {invalid}")
    print(f"mutation score: {score:.1f}% (minimum {args.min_score:.0f}%)")
    if survived:
        print("\nSurviving mutants = behaviour no test checks. Add a test that fails for each:")
        for m in survived:
            print(f"  {m.path}:{m.line_no} [{m.op}]\n    - {m.original.strip()}\n    + {m.mutated.strip()}")
    return 0 if score >= args.min_score else 1


if __name__ == "__main__":
    sys.exit(main())
