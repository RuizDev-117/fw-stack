# 50 · Communication
## UART2 link
| Item | Value |
|---|---|
| Physical layer, speed | UART 3.3 V, 115200 8N1 |
| Framing | 0xA5, length, payload ≤ 64 B, CRC-16/CCITT-FALSE |
| Integrity | CRC-16; frame discarded on mismatch |
| Malformed input | discarded; decoder resynchronises on next SOF |
## Requirements
- **REQ-COM-001**: A valid frame is delivered with its exact payload, for payload lengths 0 to 64 bytes.
- **REQ-COM-002**: A frame with any single-bit error is never delivered.
- **REQ-COM-003**: A length field above 64 is rejected without writing outside the payload buffer.
- **REQ-COM-004**: After garbage or any decode error, the next valid frame is delivered.
