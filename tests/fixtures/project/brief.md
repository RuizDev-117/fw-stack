# Firmware brief

Status: approved

Placeholder values: this file only exercises the checks of the kit.

## 1. Product
| Field | Value |
|---|---|
| What it does | placeholder |

## 2. Requirements
| ID | Requirement |
|---|---|
| REQ-SYS-001 | Hexadecimal text of any even length up to the buffer is decoded exactly. |
| REQ-SYS-002 | Text with an invalid character or odd length is rejected and reports 0 bytes. |

## 3. Platform
| Field | Value | Source |
|---|---|---|
| MCU or module (full part number) | PART-A | [DS1 §1] |

## 4. Power
| Field | Value | Source |
|---|---|---|
| Supply (type, nominal, minimum, maximum) | none | |

## 5. Pins
| Limit | Pins | Source |
|---|---|---|
| Reserved (memory, debug, crystal, on-board use) | P8, P9 | [DS1 §2] |
| Boot-mode (sampled at reset) | P7 | [DS1 §2] |
| Input-only | P6 | [DS1 §2] |

| Pin | Signal | Dir | Connects to | Pull | State at reset | Notes |
|---|---|---|---|---|---|---|
| P1 | LINK_TX | out | U2 RX | none | high-impedance; receiver has a pull-up [SCH1 §1] | |
| P2 | LINK_RX | in | U2 TX | up | high-impedance | |
| P3 | ACTUATOR | out | U3 enable | ext-down | low, actuator off [SCH1 §1] | |

## 6. Components
| Ref | Part number | Interface | Address / select | Source | Notes |
|---|---|---|---|---|---|
| U2 | PART-B | link | none | [DS1 §3] | |

## 7. Interfaces
| Interface | Signals | Speed | Data and format | When data is missing or wrong |
|---|---|---|---|---|
| link | LINK_TX, LINK_RX | 9600 baud | hexadecimal text | discard |

## 8. Safe state
| Output | Safe value | Maximum time to reach it |
|---|---|---|
| ACTUATOR | off | 10 ms |

## 9. Documents
| ID | Document | Revision | File or link |
|---|---|---|---|
| DS1 | placeholder datasheet | 1 | none |
| SCH1 | placeholder schematic | 1 | none |
| TOOL1 | placeholder tool manual | 1 | none |

## 10. Limits and preferences
| Field | Value |
|---|---|
| Out of scope | none |
