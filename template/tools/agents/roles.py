#!/usr/bin/env python3
"""Role-based model routing for any agent harness.

Skills ask for a role; this tool decides which models fill it, from .agents/models.toml.

Commands:
  doctor                         validate config; show which models fill each role
  discover                       list installed harness CLIs
  resolve ROLE [--exclude ID]    print the models for ROLE as JSON
  run ROLE --prompt-file F [--out DIR] [--exclude ID] [--timeout S]
                                 run the prompt on every model of ROLE in parallel;
                                 writes DIR/<model>.md; exit 3 when ROLE resolves to inherit
  sync-claude                    generate .claude/agents/*.md from .agents/agents/*.md

Requires Python 3.11+ (tomllib). No third-party packages.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / ".agents" / "models.toml"
INHERIT = 3  # exit code: caller must do the work in the current session


def load() -> dict:
    if not CONFIG.is_file():
        sys.exit(f"missing {CONFIG}; run the setup-models skill")
    with CONFIG.open("rb") as f:
        return tomllib.load(f)


def harness_available(cfg: dict, name: str) -> bool:
    h = cfg.get("harness", {}).get(name)
    return bool(h) and shutil.which(h["cmd"][0]) is not None


def candidates(cfg: dict, role: str, exclude: set[str]) -> list[dict]:
    spec = cfg["role"][role]
    needs = set(spec.get("needs", []))
    out = [
        m for m in cfg.get("model", [])
        if m.get("enabled", True)
        and needs <= set(m.get("tags", []))
        and m["id"] not in exclude
        and harness_available(cfg, m["harness"])
    ]
    if spec.get("prefer", "best") == "cheap":
        out.sort(key=lambda m: (m.get("cost", 5), -m.get("rank", 5)))
    else:
        out.sort(key=lambda m: (-m.get("rank", 5), m.get("cost", 5)))
    return out


def resolve(cfg: dict, role: str, exclude: set[str]) -> list[dict]:
    if role not in cfg.get("role", {}):
        sys.exit(f"unknown role '{role}'; defined: {', '.join(cfg.get('role', {}))}")
    spec, policy = cfg["role"][role], cfg.get("policy", {})
    size = min(int(spec.get("panel", 1)), int(policy.get("max_panel", 3)))
    pool = candidates(cfg, role, exclude if spec.get("exclude_author") else set())
    if policy.get("diversity", "provider") == "provider" and size > 1:
        picked, seen = [], set()
        for m in pool:                       # first pass: one per provider, in preference order
            if m["provider"] not in seen and len(picked) < size:
                picked.append(m)
                seen.add(m["provider"])
        for m in pool:                       # second pass: fill remaining slots
            if m not in picked and len(picked) < size:
                picked.append(m)
        return picked
    return pool[:size]


def command_for(cfg: dict, model: dict) -> list[str]:
    return [part.replace("{model}", model["id"]) for part in cfg["harness"][model["harness"]]["cmd"]]


def cmd_doctor(cfg: dict, _: argparse.Namespace) -> int:
    problems = 0
    known_tags = {t for r in cfg.get("role", {}).values() for t in r.get("needs", [])}
    for m in cfg.get("model", []):
        for key in ("id", "harness", "provider", "tags"):
            if key not in m:
                print(f"ERROR model {m.get('id', '?')}: missing '{key}'")
                problems += 1
        if m.get("harness") not in cfg.get("harness", {}):
            print(f"ERROR model {m.get('id')}: harness '{m.get('harness')}' not defined")
            problems += 1
        unknown = set(m.get("tags", [])) - known_tags - {"long"}
        if unknown:
            print(f"WARN  model {m['id']}: tags no role uses: {sorted(unknown)}")
        if "REPLACE" in m.get("id", "") and m.get("enabled", True):
            print(f"ERROR model {m['id']}: placeholder id is enabled")
            problems += 1
    print()
    for role in cfg.get("role", {}):
        picked = resolve(cfg, role, set())
        names = ", ".join(f"{m['id']} ({m['provider']})" for m in picked) or "inherit (current session)"
        want = cfg["role"][role].get("panel", 1)
        note = "" if len(picked) >= min(want, cfg.get("policy", {}).get("max_panel", 3)) or not picked else \
            f"  [panel {len(picked)}/{want}]"
        print(f"{role:10} -> {names}{note}")
        if not picked and cfg.get("policy", {}).get("on_missing") == "fail":
            problems += 1
    return 1 if problems else 0


def cmd_discover(cfg: dict, _: argparse.Namespace) -> int:
    for name, h in cfg.get("harness", {}).items():
        path = shutil.which(h["cmd"][0])
        print(f"{name:10} {'installed: ' + path if path else 'not installed'}")
    return 0


def cmd_resolve(cfg: dict, a: argparse.Namespace) -> int:
    picked = resolve(cfg, a.role, set(a.exclude))
    print(json.dumps([{"id": m["id"], "provider": m["provider"], "harness": m["harness"],
                       "cmd": command_for(cfg, m)} for m in picked], indent=2))
    return 0 if picked else INHERIT


def cmd_run(cfg: dict, a: argparse.Namespace) -> int:
    picked = resolve(cfg, a.role, set(a.exclude))
    if not picked:
        print(f"role '{a.role}': no model available -> inherit (do it in the current session)")
        return INHERIT
    prompt = Path(a.prompt_file).read_text()
    out = Path(a.out or ROOT / ".agents" / "runs" / f"{datetime.now():%Y%m%d-%H%M%S}-{a.role}")
    out.mkdir(parents=True, exist_ok=True)

    def one(m: dict) -> tuple[str, int]:
        safe = re.sub(r"[^\w.-]", "_", m["id"])
        try:
            p = subprocess.run(command_for(cfg, m) + [prompt], capture_output=True, text=True,
                               timeout=a.timeout, cwd=ROOT)
            (out / f"{safe}.md").write_text(p.stdout)
            if p.stderr:
                (out / f"{safe}.err").write_text(p.stderr)
            return m["id"], p.returncode
        except subprocess.TimeoutExpired:
            (out / f"{safe}.err").write_text(f"timeout after {a.timeout}s\n")
            return m["id"], 124

    with ThreadPoolExecutor(max_workers=len(picked)) as pool:
        results = list(pool.map(one, picked))
    for mid, rc in results:
        print(f"{'ok  ' if rc == 0 else 'FAIL'} {mid} (exit {rc})")
    print(f"outputs: {out}")
    return 0 if any(rc == 0 for _, rc in results) else 1


def cmd_sync_claude(cfg: dict, _: argparse.Namespace) -> int:
    """Native Claude Code subagents; model comes from the role, never hardcoded."""
    src, dst = ROOT / ".agents" / "agents", ROOT / ".claude" / "agents"
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*.md")):
        text = f.read_text()
        m = re.search(r"^role:\s*(\S+)\s*$", text, re.M)
        model = "inherit"
        if m:
            top = resolve(cfg, m.group(1), set())
            if top and top[0]["harness"] == "claude":
                model = top[0].get("alias", top[0]["id"])
        text = re.sub(r"^role:\s*\S+\s*$", f"model: {model}", text, count=1, flags=re.M)
        text = text.replace("---\n", "---\n# generated by tools/agents/roles.py sync-claude; edit .agents/agents/\n", 1)
        (dst / f.name).write_text(text)
        print(f"{f.name:28} model: {model}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    sub.add_parser("discover")
    sub.add_parser("sync-claude")
    r = sub.add_parser("resolve")
    r.add_argument("role")
    r.add_argument("--exclude", action="append", default=[], help="model id to exclude (author)")
    x = sub.add_parser("run")
    x.add_argument("role")
    x.add_argument("--prompt-file", required=True)
    x.add_argument("--out")
    x.add_argument("--exclude", action="append", default=[])
    x.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    cfg = load()
    return {"doctor": cmd_doctor, "discover": cmd_discover, "resolve": cmd_resolve,
            "run": cmd_run, "sync-claude": cmd_sync_claude}[a.cmd](cfg, a)


if __name__ == "__main__":
    sys.exit(main())
