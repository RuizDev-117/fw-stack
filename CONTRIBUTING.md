# Contributing

## Welcome
- Skills or principles that solve a recurring firmware problem, with the real case that motivated them.
- Platform-neutral improvements to the gates and checkers. The kit stays free of hardware data: no chip, board, SDK or RTOS specifics in templates, skills or scripts; those belong in each project's `docs/reference/` and `.agents/*.conf`.
- New harness adapters, with the documentation link for every path they use.
- Gate improvements that reduce false positives.

## Rules
- English throughout.
- One skill does one thing. Its `description` is a trigger condition, not a summary. Folder name = `name` field, lower-case with hyphens.
- `AGENTS.md` stays short; anything not needed in every session goes into a skill.
- Skills request roles, never models.
- Scripts are POSIX bash or Python 3.11 standard library only; they pass `shellcheck -S warning` / run with no third-party packages.
- Every gate change includes the tested inputs and expected exit codes in the PR description.
- Example code follows the kit's own rules: it must pass `gate.sh release` in `examples/`.

## Process
1. Open an issue with the problem and the proposal.
2. One change per PR against `main`.
3. CI must pass.
