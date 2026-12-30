# fw-stack

**You describe your hardware in one file. An AI agent turns it into production-grade C/C++ firmware, and scripts stop it when it cuts corners.**

For embedded developers, on any MCU, SDK or RTOS. The kit contains no chip data and no example projects: everything it knows about your board comes from your brief and your documents.

## First start

You need a board (or its schematic), the SDK of your MCU, and [Claude Code](docs/harness/claude-code.md). Other agents work too: see [docs/harness/](docs/harness/README.md).

### 1. Install it in your project

```bash
git clone https://github.com/RuizDev-117/fw-stack.git
mkdir my-firmware && cd my-firmware && git init
../fw-stack/install.sh .
```

<details><summary>Tools the checks use (Debian / Ubuntu)</summary>

```bash
sudo apt install git python3 cmake ninja-build gcc clang libclang-rt-dev clang-tidy clang-format cppcheck doxygen
pip install gcovr lizard        # inside a virtual environment, or with pipx
```
Python 3.11 or newer.
</details>

### 2. Fill in `brief.md`

It is made of short tables: what the product does, MCU and SDK, power, **pins**, components, interfaces and what must happen when something fails. For example, the pin table:

| Pin | Signal | Dir | Connects to | Pull | State at reset | Notes |
|---|---|---|---|---|---|---|
| *name in the datasheet* | *YOUR_SIGNAL* | *in / out / io* | *part and pin* | *up / down / none* | *level, and why it is safe* | |

Write what you know. Leave `TODO` where you do not know yet, and write `none` where something does not apply. Put your schematic and datasheets in `docs/reference/`.

**Prefer to talk?** Skip this step: the agent asks you and writes the brief.

### 3. Run `/fw-start`

```bash
claude
> /fw-start
```

1. It asks only for what is missing.
2. It checks your brief against the schematic and datasheets, and tells you what does not match.
3. It shows you a one-page summary. **Nothing is generated until you approve it.**
4. It writes the design and a skeleton that builds: pins, safe boot sequence, first tested module.

### 4. Build your firmware, one task at a time

```
fw-mode: driver for <component>, with evidence from the board
fw-mode: implement REQ-SYS-001
fw-mode: the device resets when <what you see>
```

The agent reads the brief and the datasheet, writes a test first, tries to break its own code, and shows you the real output. If the hardware changes, edit `brief.md` and run `/fw-start` again.

## Next project

Clone fw-stack once; install it in each project. Every project gets its own copy of the brief, rules and settings, so projects do not affect each other.

```bash
mkdir other-firmware && cd other-firmware && git init     # next to fw-stack
../fw-stack/install.sh .
```

Several boards connected, updates or two tasks at once: [guide, section 13](docs/GUIDE.md#13-several-projects).

## What happens without asking

| When | What |
|---|---|
| A command would burn fuses, lock the chip or force-push | Blocked, if your tool's command is in `.agents/guard.conf` (`/fw-start` fills it from the manuals) |
| A command would skip the checks (`--no-verify`, another `core.hooksPath`, `GATE_SKIP` on a push) | Blocked |
| The agent wants to edit the gates, the hooks or the test commands | Claude Code asks you first |
| A pin is used twice, reserved, or different in the code and the brief | Error |
| A file is edited | Format, dynamic memory, unsafe functions, documentation |
| The agent says it is done | Tests and static analysis must pass, even if the code is already committed |
| You commit / push | Changed files / everything, including the firmware build |

## Commands

| | |
|---|---|
| `/fw-start` | From brief to a project that builds |
| `fw-mode: <task>` | Feature, driver, bug, refactor |
| `/review-panel` | Review of your changes |
| `/break-it` | Tests written to make the code fail |
| `/verify-on-target` | Evidence from the board |
| `/release-gate` | GO / NO-GO for production |
| `tools/gates/gate.sh quick`, `full`, `release` | The same checks, without an agent |

## How it is built

| Layer | What it is | Tied to an agent? |
|---|---|---|
| Content | `brief.md`, `AGENTS.md`, 21 skills in the open Agent Skills format | No: Markdown |
| Verification | Gates, brief checker, host tests with sanitizers, fuzzing, mutation testing, git hooks, CI | No: bash, Python, CMake |
| Adapters | Files that tell each agent where the rest is | Yes. Claude Code is the primary one |

No model is hardcoded: skills ask for a role (`review`, `break`, `judge`) and [you map roles to models](docs/MODEL-ROLES.md), or leave everything to the one you use.

More: [guide](docs/GUIDE.md) · [testing](docs/TESTING.md) · [model roles](docs/MODEL-ROLES.md) · [agents](docs/harness/README.md) · [contributing](CONTRIBUTING.md)

<details><summary>Install with the skills CLI</summary>

```bash
npx skills add RuizDev-117/fw-stack -g
```
This installs fw-stack as one user-level skill. Then ask your agent to install fw-stack in your project: it runs `install.sh` for you. Use `-g`: a copy inside the project blocks the link from `.claude/skills` to the project's skills.
</details>

## Credits

The router, role-based models, on-demand principles, decision trail and multi-model review follow ideas of [pstack](https://github.com/cursor/plugins) by Lauren Tan ([@poteto](https://github.com/poteto)), MIT licensed. fw-stack is independent, not affiliated with Cursor or the author. The brief-driven start and the firmware content are its own.

[MIT](LICENSE) © 2026 Alejandro Martinez Ruiz
