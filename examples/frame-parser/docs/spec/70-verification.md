# 70 · Verification
| Requirement | Method | Where | Pass criterion |
|---|---|---|---|
| REQ-COM-001 | unit, property | test/host/unit/test_frame*.c | 20000 random payloads round-trip |
| REQ-COM-002 | property, fuzz | test/host/unit/test_frame_props.c | no single-bit error delivered |
| REQ-COM-003 | unit, fuzz | test/host/unit/test_frame.c | ASan clean; ERR_LENGTH returned |
| REQ-COM-004 | unit, property | test/host/unit/test_frame*.c | next frame delivered |
| REQ-SYS-001 | unit | test/host/unit/test_timeutil.c | all wrap offsets |
| REQ-SYS-002 | unit | test/host/unit/test_frame.c | decoder recovers from invalid state |
| REQ-REL-001 | hil, fault-injection | test/target/link_storm | 10 s framing-error storm, no reset, next frame delivered |
