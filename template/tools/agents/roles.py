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
  sync-claude [--exclude ID] [--check]
                                 generate .claude/agents/*.md from .agents/agents/*.md, one native
                                 subagent per panel seat; --check fails if they are out of date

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
MAX_ARG = 100_000
INHERIT = 3  # exit code: caller must do the work in the current session


def load() -> dict:
    if not CONFIG.is_file():
        sys.exit(f"missing {CONFIG}; run the setup-models skill")
    with CONFIG.open("rb") as f:
        return tomllib.load(f)


def harness_available(cfg: dict, name: str) -> bool:
    h = cfg.get("harness", {}).get(name)
    return bool(h) and shutil.which(h["cmd"][0]) is not None


def candidates(cfg: dict, role: str, exclude: set[str], installed_only: bool = True) -> list[dict]:
    spec = cfg["role"][role]
    needs = set(spec.get("needs", []))
    out = [
        m for m in cfg.get("model", [])
        if m.get("enabled", True)
        and needs <= set(m.get("tags", []))
        and m["id"] not in exclude
        and (not installed_only or harness_available(cfg, m["harness"]))
    ]
    if spec.get("prefer", "best") == "cheap":
        out.sort(key=lambda m: (m.get("cost", 5), -m.get("rank", 5)))
    else:
        out.sort(key=lambda m: (-m.get("rank", 5), m.get("cost", 5)))
    return out


def resolve(cfg: dict, role: str, exclude: set[str], installed_only: bool = True) -> list[dict]:
    """Models for a role. Without an explicit exclude, policy.author is kept out of author-excluded roles."""
    exclude = exclude or set(cfg.get("policy", {}).get("author", []))
    if role not in cfg.get("role", {}):
        sys.exit(f"unknown role '{role}'; defined: {', '.join(cfg.get('role', {}))}")
    spec, policy = cfg["role"][role], cfg.get("policy", {})
    size = min(int(spec.get("panel", 1)), int(policy.get("max_panel", 3)))
    pool = candidates(cfg, role, exclude if spec.get("exclude_author") else set(), installed_only)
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
    if len(prompt.encode()) > MAX_ARG:                   # the OS limits one argument to 128 KiB
        brief = (out / "prompt.txt").resolve()
        brief.write_text(prompt)
        prompt = f"Read the file {brief} in full and follow the instructions in it."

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


GENERATED = "# generated by tools/agents/roles.py sync-claude; edit .agents/agents/ and .agents/models.toml"


def render_claude_agents(cfg: dict, exclude: set[str]) -> dict[str, str]:
    """One Claude Code subagent per panel seat; models come from the role, never from the kit.

    A role resolved to three Claude-harness models yields <name>, <name>-2, <name>-3, each
    pinned to a different model. Seats served by other harnesses stay reachable through
    `roles.py run`. Output depends only on the repository, not on which CLIs this machine has,
    so CI can check it. A role with no Claude-harness model yields one subagent with model: inherit.
    """
    out: dict[str, str] = {}
    for f in sorted((ROOT / ".agents" / "agents").glob("*.md")):
        text = f.read_text()
        m = re.search(r"^role:\s*(\S+)\s*$", text, re.M)
        seats = [x for x in resolve(cfg, m.group(1), exclude, installed_only=False) if x["harness"] == "claude"] if m else []
        models = [x.get("alias", x["id"]) for x in seats] or ["inherit"]
        for i, model in enumerate(models, start=1):
            name = f.stem if i == 1 else f"{f.stem}-{i}"
            body = re.sub(r"^role:\s*\S+\s*$", f"model: {model}", text, count=1, flags=re.M)
            body = re.sub(r"^name:\s*\S+\s*$", f"name: {name}", body, count=1, flags=re.M)
            out[f"{name}.md"] = body.replace("---\n", f"---\n{GENERATED}\n", 1)
    return out


def cmd_sync_claude(cfg: dict, a: argparse.Namespace) -> int:
    dst = ROOT / ".claude" / "agents"
    wanted = render_claude_agents(cfg, set(a.exclude))
    current = {p.name: p.read_text() for p in dst.glob("*.md") if GENERATED in p.read_text()} if dst.is_dir() else {}
    if a.check:
        stale = sorted(n for n in set(wanted) | set(current) if wanted.get(n) != current.get(n))
        for n in stale:
            print(f"stale: .claude/agents/{n}")
        print("sync-claude --check: " + ("out of date; run roles.py sync-claude" if stale else "up to date"))
        return 1 if stale else 0
    dst.mkdir(parents=True, exist_ok=True)
    for n in set(current) - set(wanted):                 # drop seats that no longer exist
        (dst / n).unlink()
    for n, body in sorted(wanted.items()):
        (dst / n).write_text(body)
        model = re.search(r"^model:\s*(\S+)", body, re.M)
        print(f"{n:28} model: {model.group(1) if model else '?'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")
    sub.add_parser("discover")
    sc = sub.add_parser("sync-claude")
    sc.add_argument("--exclude", action="append", default=[], help="model id kept out of panels; default: policy.author in models.toml")
    sc.add_argument("--check", action="store_true", help="exit 1 if .claude/agents differs from what would be generated")
    r = sub.add_parser("resolve")
    r.add_argument("role")
    r.add_argument("--exclude", action="append", default=[], help="model id to exclude; default: policy.author")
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
