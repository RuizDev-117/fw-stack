#!/usr/bin/env python3
"""Validates brief.md and the design derived from it in docs/spec.

Checks:
  brief.md     pins: cells that are not plain pin names (ranges, comments), missing limit rows,
               duplicates, reserved pins, boot-mode pins without boot-ok, outputs on
               input-only pins, outputs without a reset state; components: repeated bus
               address; interfaces: signals that are not in the pin table
  pins.h       platform/**/pins.h, when present, defines PIN_<SIGNAL> for every signal, with
               the pin name of the brief on the same line, and nothing that is not in the brief
  budget.toml  flash/RAM totals within margin, stack margins, CPU load per core,
               rate-monotonic priority order of periodic tasks
  requirements every REQ-XXX-NNN of the brief and docs/spec is listed in verification.md
  citations    every [ID §section] in the brief, docs/spec, .agents/*.conf and the firmware
               sources names a document of brief.md section 9
  rules        guard.conf and checks.conf lines are <regex><TAB><text> with a valid regex
  --strict     also: brief approved, no TODO left, all budget values measured, pin limits
               cited, every host-tested requirement has a test whose name contains its ID,
               at least one irreversible-operation rule in .agents/guard.conf

Usage: tools/spec/check_spec.py [--brief brief.md] [--spec docs/spec] [--tests test] [--strict]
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
PIN_NAME = re.compile(r"\w+(\.\w+)*[+#-]?")   # P1, P0.13, D+; not a range, list or comment
LIMITS = ("reserved", "boot-mode", "input-only")
DIRS = {"in", "out", "io", "analog", "power"}
SOURCE_DIRS = ("core", "platform", "app")
SECTIONS = ("Product", "Requirements", "Platform", "Power", "Pins", "Components", "Interfaces",
            "Safe state", "Documents", "Limits and preferences")
HOST_METHODS = {"unit", "property", "fuzz", "mutation"}


class Report:
    def __init__(self, strict: bool) -> None:
        self.strict, self.errors, self.warnings = strict, [], []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str, strict_error: bool = False) -> None:
        (self.errors if (strict_error and self.strict) else self.warnings).append(msg)


class Brief:
    """brief.md as sections of tables. Rows are dicts keyed by column title."""

    def __init__(self, path: Path) -> None:
        raw = path.read_text()
        self.text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), raw, flags=re.S)
        status = re.search(r"^Status:\s*(\w+)", self.text, re.M)
        self.status = status.group(1).lower() if status else "missing"
        self.sections = {re.sub(r"^\d+\.\s*", "", title.strip()): body for title, body in
                         re.findall(r"^## (.+?)$(.*?)(?=^## |\Z)", self.text, re.M | re.S)}

    def rows(self, section: str, first_column: str) -> list[dict[str, str]]:
        """Filled rows of the table in `section` whose first column is `first_column`."""
        header, out = None, []
        for line in self.sections.get(section, "").splitlines():
            if not line.strip().startswith("|"):
                header = None
                continue
            cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            if header is None:
                header = cells
            elif header[0] == first_column and not set("".join(cells)) <= set("-: ") \
                    and cells[0] not in {"", "TODO", "none"}:
                out.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
        return out


def names(cell: str) -> list[str]:
    return [n.strip().strip("`") for n in cell.split(",") if n.strip() and n.strip() not in {"none", "TODO"}]


def pin_id(name: str) -> str:
    return name.casefold()   # p8 and P8 are the same pin


def check_pin_names(where: str, pins: list[str], r: Report) -> None:
    """A cell that cannot be read as pin names is an error: skipping it would approve a forbidden pin."""
    for pin in pins:
        if "TODO" not in pin and not PIN_NAME.fullmatch(pin):
            r.error(f"pins: {where}: '{pin}' is not a pin name; list every pin, separated by commas, "
                    f"without ranges or comments")


def check_brief(b: Brief, r: Report) -> None:
    for title in SECTIONS:
        if title not in b.sections:
            r.error(f"brief: section '{title}' not found; keep the headings of the template")
    if b.status not in {"draft", "approved"}:
        r.error("brief: needs a line 'Status: draft' or 'Status: approved'")
    pending = {t: body.count("TODO") for t, body in b.sections.items() if "TODO" in body}
    if pending:
        r.warn("brief: TODO in " + ", ".join(f"{t} ({n})" for t, n in pending.items()), strict_error=True)
    if b.status == "approved" and pending:
        r.error("brief: approved but still has TODO; write `none` for what does not apply")
    if b.status == "draft":
        code = [d for d in SOURCE_DIRS if any(Path(d).rglob("*.c")) or any(Path(d).rglob("*.cpp"))]
        r.warn("brief: status is draft" + (f", but {', '.join(code)} already has code" if code else ""),
               strict_error=True)

    limits = {row["Limit"].split(" ")[0].lower(): row for row in b.rows("Pins", "Limit")}
    for key in LIMITS:
        if "Pins" in b.sections and key not in limits:
            r.error(f"pins: limit row '{key}' not found; keep the rows of the template and write `none`")
    reserved, boot, input_only = ({pin_id(n) for n in names(limits.get(k, {}).get("Pins", ""))} for k in LIMITS)
    for row in limits.values():
        check_pin_names(f"limit '{row['Limit']}'", names(row.get("Pins", "")), r)
        if names(row.get("Pins", "")) and not CITATION.search(row.get("Source", "")):
            r.warn(f"pins: limit '{row['Limit']}' has no source", strict_error=True)

    by_pin, by_signal = defaultdict(list), defaultdict(list)
    for p in b.rows("Pins", "Pin"):
        pin, sig, d, notes = p["Pin"], p.get("Signal", ""), p.get("Dir", ""), p.get("Notes", "")
        check_pin_names(f"signal {sig}", [pin], r)
        by_pin[pin_id(pin)].append(p)
        by_signal[sig].append(pin)
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", sig):
            r.error(f"pins: {pin}: signal '{sig}' must be UPPER_CASE; it becomes PIN_<SIGNAL>")
        if d not in DIRS:
            r.error(f"pins: {pin} ({sig}): dir '{d}' is not one of {', '.join(sorted(DIRS))}")
        if pin_id(pin) in reserved:
            r.error(f"pins: {pin} ({sig}) is reserved")
        if pin_id(pin) in boot and "boot-ok:" not in notes:
            r.error(f"pins: {pin} ({sig}) is sampled at reset; add 'boot-ok: <reason>' in Notes")
        if pin_id(pin) in input_only and d in {"out", "io"}:
            r.error(f"pins: {pin} ({sig}) is input-only but dir is '{d}'")
        if d in {"out", "io"} and p.get("State at reset", "") in {"", "TODO", "none"}:
            r.error(f"pins: {pin} ({sig}) drives a signal but has no state at reset")
    for rows in by_pin.values():
        if len(rows) > 1 and not all("shared" in x.get("Notes", "") for x in rows):
            r.error(f"pins: {rows[0]['Pin']} used {len(rows)} times: {', '.join(x['Signal'] for x in rows)} "
                    f"(write 'shared' in Notes if intended)")
    for sig, pins in by_signal.items():
        if len(pins) > 1:
            r.error(f"pins: signal {sig} on several pins: {', '.join(pins)}")

    seen: dict[tuple[str, str], str] = {}
    for c in b.rows("Components", "Ref"):
        key = (c.get("Interface", "").lower(), c.get("Address / select", "").lower())
        if key[1] in {"", "none", "todo"}:
            continue
        if key in seen:
            r.error(f"components: {seen[key]} and {c['Ref']} share {c['Interface']} address {c['Address / select']}")
        seen[key] = c["Ref"]
    for i in b.rows("Interfaces", "Interface"):
        for sig in names(i.get("Signals", "")):
            if sig not in by_signal:
                r.error(f"interfaces: {i['Interface']} uses signal {sig}, which is not in the pin table")

    check_pins_header({s: p[0] for s, p in by_signal.items()}, b, r)


def check_pins_header(signals: dict[str, str], b: Brief, r: Report) -> None:
    dirs = {p.get("Signal"): p.get("Dir") for p in b.rows("Pins", "Pin")}
    for header in Path("platform").rglob("pins.h"):
        defined = {}
        for line in header.read_text().splitlines():
            m = re.match(r"\s*#\s*define\s+PIN_([A-Z0-9_]+)\b(.*)", line)
            if m:
                defined[m.group(1)] = m.group(2)
        for sig, pin in signals.items():
            lines = [v for k, v in defined.items() if k == sig or k.startswith(sig + "_")]
            if not lines and dirs.get(sig) != "power":
                r.error(f"pins.h: PIN_{sig} is missing ({pin} in the brief)")
            elif lines and not any(re.search(rf"(?<!\w){re.escape(pin)}(?!\w)", v) for v in lines):
                r.error(f"pins.h: PIN_{sig} does not name {pin}, the pin in the brief")
        for name in defined:
            if not any(name == s or name.startswith(s + "_") for s in signals):
                r.error(f"pins.h: PIN_{name} is not in the brief")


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
                       f"'{b['name']}' ({b['period_ms']} ms): not rate-monotonic; justify it in architecture.md")


def check_traceability(brief: Brief, spec: Path, tests: Path, r: Report) -> None:
    verification = spec / "verification.md"
    defined = {req: "brief.md" for req in REQ.findall(brief.sections.get("Requirements", ""))}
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
            r.error(f"trace: {req} ({src}) missing from verification.md")
    for req in sorted(set(rows) - set(defined)):
        r.warn(f"trace: {req} in verification.md is not defined in the brief or the spec")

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


def check_sources(brief_path: Path, brief: Brief, spec: Path, agents: Path, r: Report) -> None:
    ids = {row["ID"] for row in brief.rows("Documents", "ID")}
    files = sorted(spec.glob("*.md")) + sorted(spec.glob("*.toml")) + \
        [p for p in (agents / "guard.conf", agents / "checks.conf") if p.is_file()] + \
        [p for d in SOURCE_DIRS for p in sorted(Path(d).rglob("*")) if p.suffix in {".c", ".h", ".cpp", ".hpp", ".cc"}]
    texts = [(brief_path.name, brief.text)] + [(str(f), f.read_text(errors="ignore")) for f in files]
    for name, text in texts:
        for n, line in enumerate(text.splitlines(), start=1):
            for cid in CITATION.findall(line):
                if cid not in ids:
                    r.error(f"sources: {name}:{n} cites [{cid} §...], which is not in section 9 of the brief")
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
    ap.add_argument("--brief", default="brief.md")
    ap.add_argument("--spec", default="docs/spec")
    ap.add_argument("--tests", default="test")
    ap.add_argument("--agents", default=".agents")
    ap.add_argument("--strict", action="store_true", help="release mode: estimates and TODOs are errors")
    a = ap.parse_args()
    brief_path, spec = Path(a.brief), Path(a.spec)
    needed = [brief_path] + [spec / n for n in ("architecture.md", "budget.toml", "reliability.md", "verification.md")]
    missing = [str(p) for p in needed if not p.is_file()]
    if missing:
        print(f"check_spec: missing {', '.join(missing)}", file=sys.stderr)
        return 2

    r = Report(a.strict)
    brief = Brief(brief_path)
    check_brief(brief, r)
    try:
        check_budget(spec / "budget.toml", r)
    except tomllib.TOMLDecodeError as e:
        r.error(f"budget.toml: invalid TOML: {e}")
    check_traceability(brief, spec, Path(a.tests), r)
    check_sources(brief_path, brief, spec, Path(a.agents), r)

    for w in r.warnings:
        print(f"WARN  {w}")
    for e in r.errors:
        print(f"ERROR {e}")
    print(f"check_spec{' --strict' if a.strict else ''}: {len(r.errors)} errors, {len(r.warnings)} warnings")
    return 1 if r.errors else 0


if __name__ == "__main__":
    sys.exit(main())
