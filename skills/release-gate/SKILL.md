---
name: release-gate
description: Decide whether a firmware build is ready for production - runs the release verification level, checks traceability, target evidence, soak results and production settings, and lists blockers. Use before tagging a release, building for manufacturing, or shipping an OTA update.
---
# release-gate

Output: a release report with GO / NO-GO and blockers. This skill does not fix anything.

## 1. Automated
`tools/gates/gate.sh release` → build, host tests under sanitizers, lint, complexity, docs, strict spec (every REQ traced), coverage thresholds, fuzz session, mutation score.

## 2. Evidence (read, do not assume)
| Item | Source | Required |
|---|---|---|
| Every REQ has a passing test or inspection record | `verification.md`, test results | yes |
| Target functional tests | `.verify/` logs for this commit | yes |
| Fault-injection scenarios from `reliability.md` | `.verify/` logs | yes |
| Soak test | log ≥ duration in `verification.md`; no reset; heap/stack stable | yes |
| Review panel | no open ACT findings | yes |
| Size | flash/RAM within `budget.toml` margin | yes |
| Decision trail | for long or unattended work in this release, `decisions.tsv` reviewed and committed | when kept |

## 3. Production configuration
- Debug logs at production level; no test hooks, no debug shells enabled.
- Assertions: policy per `principle-fail-safe` (production asserts reset into safe state, not hang).
- Watchdogs enabled; brownout detector enabled at the minimum supply voltage in the brief.
- Version embedded (semantic version + git hash) and readable over the service interface.
- Security items from section 10 of the brief (secure boot, flash encryption, readout protection) **listed for the user** with their irreversible consequences; never executed by the agent.
- Update path tested: OTA/bootloader update and rollback from the previous release.

## 4. Report
GO only if every required row passes. Otherwise NO-GO with blockers ordered by risk, each with the evidence missing and how to obtain it.
