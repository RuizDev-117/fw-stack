---
name: show-me-your-work
description: Keep a reviewable decision trail during long, autonomous or multi-phase firmware work - one TSV row per decision with phase, reason, evidence and result - so a reviewer can reconstruct what was decided and why without rereading the session. Use for unattended runs, multi-phase plans, work the user reviews after stepping away, or when asked to show the work.
---
# show-me-your-work

The trail answers one question for a reviewer: *what was decided, why, on what evidence, and did it work?*

## The log
- One file: `.agents/trail/decisions.tsv`. Local by default (git-ignored); commit it (`git add -f`) when a reviewer needs the trail to trust the result.
- Columns: `ts` · `phase` · `decision` · `why` · `evidence` · `result`.
- Append with `scripts/log.sh` from this skill's folder (`.agents/skills/show-me-your-work/` after `install.sh`), which writes the timestamp and strips tabs and newlines:
  ```bash
  <skill-folder>/scripts/log.sh "<phase>" "<decision>" "<why>" "<evidence>" "<result>"
  ```
- Other skills send their audit trail here instead of keeping their own. Refer to this skill by name; do not restate the format elsewhere.

## One row per decision
Log a row when:
- you choose between real alternatives;
- you change direction, or an approach fails (the failure and its evidence are the row);
- a hypothesis is confirmed or refuted;
- a gate, test or target run decides what happens next.

Do not log routine steps that change nothing ("opened file", "ran build, passed" when nothing depended on it).

## Writing rows a reviewer can trust
- `decision`: the choice, stated so it can be checked ("Use SOF + length framing, not inter-byte timeout").
- `why`: the reason with numbers or constraints, not adjectives.
- `evidence`: something the reviewer can open: `file:line`, test name, log path under `.verify/`, commit SHA, spec section, `[doc-id §section]`.
- `result`: what happened after acting on it: `kept`, `reverted`, `superseded by row N`, or the measured outcome.
- Plain language; one row, one decision.

## Durable decisions go to the spec
The trail records how the work got somewhere. Anything that changes what the product *is* (pins, budgets, architecture, protocol, failure handling) must also be written into `brief.md` (developer's decision) or `docs/spec/` (design); the spec is the source of truth, and the trail row points to the section changed.

## Review
At the end of the run, summarise the trail for the user: decisions taken, reverted approaches and why, open items. Offer to commit the log when the work will be reviewed later.
