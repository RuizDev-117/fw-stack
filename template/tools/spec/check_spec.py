#!/usr/bin/env python3
"""Validates the firmware definition in docs/spec before and during development.

Checks:
  pins.toml    duplicate pins and signals, reserved pins, strapping pins without
               justification, outputs on input-only pins, outputs without boot state
  budget.toml  flash/RAM totals within margin, stack margins, CPU load per core,
               rate-monotonic priority order of periodic tasks
  *.md         every REQ-XXX-NNN defined in the spec is listed in 70-verification.md
  citations    every [ID §section] in the spec and in .agents/*.conf names a document
               listed in docs/reference/INDEX.md
  rules        guard.conf and checks.conf lines are <regex><TAB><text> with a valid regex
  --strict     also: no TODO left, all budget values measured, every host-tested
               requirement has a test whose name contains its ID, [mcu].source set,
               at least one irreversible-operation rule in .agents/guard.conf

Usage: tools/spec/check_spec.py [--spec docs/spec] [--tests test] [--strict]
Exit:  0 ok, 1 errors found, 2 missing files.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tomllib
from collections import defaultdict
from pathlib import Path

REQ = re.compile(r"\bREQ-[A-Z]+-\d{3}\b")
CITATION = re.compile(r"\[([A-Za-z][A-Za-z0-9_-]*)\s+§")
SPEC_FILES = ("00-product.md", "10-platform.md", "20-hardware.md", "30-architecture.md",
              "40-resources.md", "50-communication.md", "60-reliability.md")
HOST_METHODS = {"unit", "property", "fuzz", "mutation"}


class Report:
    def __init__(self, strict: bool) -> None:
        self.strict, self.errors, self.warnings = strict, [], []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str, strict_error: bool = False) -> None:
        (self.errors if (strict_error and self.strict) else self.warnings).append(msg)


def check_pins(path: Path, r: Report) -> None:
    data = tomllib.loads(path.read_text())
    mcu = data.get("mcu", {})
    reserved, strapping, input_only = (set(mcu.get(k, [])) for k in ("reserved", "strapping", "input_only"))
    by_pin, by_signal = defaultdict(list), defaultdict(list)
    for p in data.get("pin", []):
        name, sig, d = p.get("pin", "?"), p.get("signal", "?"), p.get("dir", "")
        by_pin[name].append(p)
        by_signal[sig].append(name)
        if d not in {"in", "out", "io", "analog", "power"}:
            r.error(f"pins: {name} ({sig}): dir '{d}' not in in|out|io|analog|power")
        if name in reserved:
            r.error(f"pins: {name} ({sig}) is reserved on {mcu.get('part', 'this MCU')}")
        if name in strapping and not p.get("strapping_ok"):
            r.error(f"pins: {name} ({sig}) is a strapping pin; add strapping_ok with the justification")
        if name in input_only and d in {"out", "io"}:
            r.error(f"pins: {name} ({sig}) is input-only but dir is '{d}'")
        if d in {"out", "io"} and not p.get("boot_state"):
            r.warn(f"pins: {name} ({sig}) drives an output but has no boot_state", strict_error=True)
    for name, entries in by_pin.items():
        if len(entries) > 1 and not all(e.get("shared") for e in entries):
            r.error(f"pins: {name} assigned {len(entries)} times: "
                    f"{', '.join(e.get('signal', '?') for e in entries)} (set shared = true if intended)")
    for sig, pins in by_signal.items():
        if len(pins) > 1:
            r.error(f"pins: signal {sig} on several pins: {', '.join(pins)}")
    if mcu.get("part", "TODO") == "TODO":
        r.warn("pins: [mcu].part not set", strict_error=True)
    if not mcu.get("source"):
        r.warn("pins: [mcu].source empty: cite the datasheet and schematic the pin lists come from",
               strict_error=True)


def check_budget(path: Path, r: Report) -> None:
    data = tomllib.loads(path.read_text())
    mem, cpu, tasks = data.get("memory", {}), data.get("cpu", {}), data.get("task", [])
    margin = mem.get("margin_pct", 25) / 100.0
    parts = mem.get("part", [])
    for key, total in (("flash_kb", mem.get("flash_kb", 0)), ("ram_kb", mem.get("ram_kb", 0))):
        used = sum(p.get(key, 0) for p in parts)
        if key == "ram_kb":
            used += sum(t.get("stack_bytes", 0) for t in tasks) / 1024.0
        if total <= 0:
            r.warn(f"budget: memory.{key} not set", strict_error=True)
        elif used > total * (1 - margin):
            r.error(f"budget: {key} used {used:.1f} > {total * (1 - margin):.1f} "
                    f"({total} with {margin:.0%} margin)")
    for p in parts:
        if not p.get("measured"):
            r.warn(f"budget: memory part '{p.get('name')}' is an estimate (measured = false)", strict_error=True)

    load: dict[int, float] = defaultdict(float)
    for t in tasks:
        name, stack, hwm = t.get("name", "?"), t.get("stack_bytes", 0), t.get("stack_hwm_bytes", 0)
        if hwm == 0:
            r.warn(f"budget: task '{name}' stack not measured (stack_hwm_bytes = 0)", strict_error=True)
        elif stack and hwm / stack < 0.25:
            r.error(f"budget: task '{name}' stack margin {hwm / stack:.0%} < 25% ({hwm} of {stack} bytes free)")
        if t.get("period_ms", 0) > 0:
            load[t.get("core", 0)] += t.get("wcet_us", 0) / (t["period_ms"] * 1000.0)
    max_load = cpu.get("max_load_pct", 70) / 100.0
    for core, u in sorted(load.items()):
        if u > max_load:
            r.error(f"budget: core {core} periodic load {u:.0%} > {max_load:.0%}")

    higher_is_higher = cpu.get("priority_order", "higher-number-higher") == "higher-number-higher"
    periodic = [t for t in tasks if t.get("period_ms", 0) > 0]
    for a in periodic:
        for b in periodic:
            if a.get("core", 0) != b.get("core", 0) or a["period_ms"] >= b["period_ms"]:
                continue
            pa, pb = a.get("priority", 0), b.get("priority", 0)
            if (pa < pb) if higher_is_higher else (pa > pb):
                r.warn(f"budget: '{a['name']}' ({a['period_ms']} ms) has lower priority than "
                       f"'{b['name']}' ({b['period_ms']} ms): not rate-monotonic; justify it in 30-architecture.md")


def check_traceability(spec: Path, tests: Path, r: Report) -> None:
    verification = spec / "70-verification.md"
    defined: dict[str, str] = {}
    for md in sorted(spec.glob("*.md")):
        if md.name == verification.name:
            continue
        for req in REQ.findall(md.read_text()):
            defined.setdefault(req, md.name)
        if r.strict and "TODO" in md.read_text():
            r.error(f"spec: {md.name} still contains TODO")

    rows: dict[str, str] = {}
    for line in verification.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and REQ.fullmatch(cells[0]):
            rows[cells[0]] = cells[1].lower()

    for req, src in sorted(defined.items()):
        if req not in rows:
            r.error(f"trace: {req} ({src}) missing from 70-verification.md")
    for req in sorted(set(rows) - set(defined)):
        r.warn(f"trace: {req} in 70-verification.md is not defined in any spec file")

    if not r.strict:
        return
    if "TODO" in verification.read_text():
        r.error(f"spec: {verification.name} still contains TODO")
    test_text = "\n".join(p.read_text(errors="ignore") for p in tests.rglob("*") if p.is_file()
                          and p.suffix in {".c", ".cpp", ".py", ".h"}) if tests.is_dir() else ""
    for req, method in sorted(rows.items()):
        if {m.strip() for m in re.split(r"[,/ ]+", method)} & HOST_METHODS:
            ident = re.compile(r"\b\w*" + req.replace("-", "_") + r"\w*\s*\(")
            if not ident.search(test_text):
                r.error(f"trace: {req} uses a host method ({method}) but no test function under {tests}/ "
                        f"has {req.replace('-', '_')} in its name")


def reference_ids(index: Path) -> set[str]:
    ids = set()
    if index.is_file():
        for line in re.sub(r"<!--.*?-->", "", index.read_text(), flags=re.S).splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if line.strip().startswith("|") and cells and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", cells[0]) \
                    and cells[0] != "ID":
                ids.add(cells[0])
    return ids


def check_sources(spec: Path, reference: Path, agents: Path, r: Report) -> None:
    ids = reference_ids(reference / "INDEX.md")
    if not (reference / "INDEX.md").is_file():
        r.warn(f"sources: {reference}/INDEX.md missing; hardware facts have nowhere to come from",
               strict_error=True)
    files = sorted(spec.glob("*.md")) + sorted(spec.glob("*.toml")) + \
        [p for p in (agents / "guard.conf", agents / "checks.conf") if p.is_file()]
    for f in files:
        for n, line in enumerate(f.read_text().splitlines(), start=1):
            for cid in CITATION.findall(line):
                if cid not in ids:
                    r.error(f"sources: {f.name}:{n} cites [{cid} §...] but {cid} is not in INDEX.md")
    for f in (agents / "guard.conf", agents / "checks.conf"):
        for n, line in enumerate(f.read_text().splitlines() if f.is_file() else [], start=1):
            if not line.strip() or line.startswith("#"):
                continue
            regex, _, reason = line.partition("\t")
            if not reason.strip():
                r.error(f"rules: {f.name}:{n} is not <regex><TAB><text>")
            elif subprocess.run(["grep", "-qE", "--", regex], input=b"", capture_output=True).returncode > 1:
                r.error(f"rules: {f.name}:{n} has an invalid regex: {regex}")
    guard = agents / "guard.conf"
    rules = [l for l in guard.read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")] \
        if guard.is_file() else []
    if not rules:
        r.warn("sources: .agents/guard.conf declares no irreversible operations of the programming tools",
               strict_error=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", default="docs/spec")
    ap.add_argument("--tests", default="test")
    ap.add_argument("--reference", default="docs/reference")
    ap.add_argument("--agents", default=".agents")
    ap.add_argument("--strict", action="store_true", help="release mode: estimates and TODOs are errors")
    a = ap.parse_args()
    spec, tests = Path(a.spec), Path(a.tests)

    missing = [f for f in ("pins.toml", "budget.toml", "70-verification.md") if not (spec / f).is_file()]
    if missing:
        print(f"check_spec: missing in {spec}: {', '.join(missing)}", file=sys.stderr)
        return 2

    r = Report(a.strict)
    for name in SPEC_FILES:
        if not (spec / name).is_file():
            r.warn(f"spec: {name} missing")
    for name, fn in (("pins.toml", check_pins), ("budget.toml", check_budget)):
        try:
            fn(spec / name, r)
        except tomllib.TOMLDecodeError as e:
            r.error(f"{name}: invalid TOML: {e}")
    check_traceability(spec, tests, r)
    check_sources(spec, Path(a.reference), Path(a.agents), r)

    for w in r.warnings:
        print(f"WARN  {w}")
    for e in r.errors:
        print(f"ERROR {e}")
    print(f"check_spec{' --strict' if a.strict else ''}: {len(r.errors)} errors, {len(r.warnings)} warnings")
    return 1 if r.errors else 0


if __name__ == "__main__":
    sys.exit(main())
