# 60 · Reliability
## Requirements
- **REQ-SYS-001**: Timeouts behave identically across the 32-bit millisecond tick wrap (49.7 days).
- **REQ-SYS-002**: A corrupted decoder state is detected and the decoder recovers without reset.
- **REQ-REL-001**: The link task recovers from a UART framing error storm of 10 s without reset.
