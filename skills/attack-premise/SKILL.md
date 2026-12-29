---
name: attack-premise
description: Stop and question the diagnosis when a firmware bug survives two fix attempts, when the same approach repeats without progress, or when a fix moves the symptom elsewhere.
---
# attack-premise

1. **Stop fixing.** No code edits in this skill.
2. **List every assumption** behind the current diagnosis. In firmware, check these first; they are the usual false ones:
   - the flashed binary is the one just built (compare build hash/time in the boot log);
   - the hardware is sound: stable supply, pull-ups present, correct logic level, shared ground, cable;
   - the effective configuration is the expected one (effective SDK configuration, real peripheral clock, pin mux);
   - the symptom happens where it is observed (late logs and UART buffering shift apparent timing);
   - only one context touches the resource (ISR, other task, DMA, other core);
   - the chip errata does not apply (check the errata document in `docs/reference/`, not memory).
3. **For each assumption:** the evidence for it, and the cheapest experiment that would refute it (a debug GPIO, a register dump, a multimeter reading, a minimal test).
4. **Optional:** send the assumptions and evidence to role `reason` for independent hypotheses.
5. **Run experiments**, cheapest first. Record results.
6. Continue only with the diagnosis that survives. If none does, report the refuted assumptions and the missing information to the user.
7. Log every hypothesis, experiment and result in the decision trail (`show-me-your-work`). A hardware fact learned goes into `brief.md` with its source, once the user agrees.
