# 70 · Verification

Every requirement in docs/spec appears in this table. `check_spec.py` enforces it; with `--strict`,
rows using host methods (unit, property, fuzz) must have a test whose name contains the ID (`REQ_COM_001`).

Methods: `unit`, `property`, `fuzz`, `mutation`, `emulator`, `hil`, `fault-injection`, `stress`, `soak`, `inspection`, `analysis`.

| Requirement | Method | Where | Pass criterion |
|---|---|---|---|
| REQ-SYS-001 | TODO | TODO | TODO |
| REQ-HW-001 | TODO | TODO | TODO |
| REQ-ARC-001 | TODO | TODO | TODO |
| REQ-COM-001 | TODO | TODO | TODO |
| REQ-REL-001 | TODO | TODO | TODO |

## Soak and stress profile
| Test | Duration | Load | Monitored | Pass criterion |
|---|---|---|---|---|
| Soak | TODO h | nominal | resets, min heap, stack HWM, latency | no reset; heap and HWM stable |
