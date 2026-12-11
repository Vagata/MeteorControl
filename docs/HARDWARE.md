# Hardware reference

| Property | Verified target |
|---|---|
| Retail model | Forgeon Meteor 98%, Spanish layout |
| VID:PID | 258A:019D |
| USB revision | 0x1004 |
| Manufacturer | SINO WEALTH |
| Product | StarTec MKGP98 Keyboard |
| Interface | 1 |
| RGB collection | COL07, FF02/0002 |
| Feature report | 520 bytes |
| LED slots | 126, 98 mapped |

Interface 0 exposes standard keyboard functionality. Interface 1 includes multimedia, system, keyboard, mouse and vendor collections. COL03 (FF02/1) has a 4-byte input report; COL05 (FF00/1) a 6-byte feature report; COL06 (FF00/1) a 1032-byte feature report; COL07 (FF02/2) an 8-byte input and 520-byte feature report. Only COL07 is authorized for RGB writes. Require a unique matching device; never assume other products with the same VID/PID are compatible.

## Physical controls and unresolved research

The knob adjusts volume in normal mode; short press mutes. Holding it switches to side-light mode, rotation changes side brightness and short presses cycle side effects. Fn+Esc and Fn+Delete were observed to affect lighting; Fn+Enter showed no apparent effect. Side strips are unaffected by the known key RGB packet. Passive captures produced no input events during side-light adjustments; this is not proof of protocol absence. No verified USB side-light write command exists.

The normalized Spanish JSON layout is canonical. LED indices are not HID key codes. Numeric keypad names were normalized to avoid duplicate legends. Keep 28 unmapped slots black; geometry is approximate. Never publish device paths containing instance identifiers or serial numbers.
