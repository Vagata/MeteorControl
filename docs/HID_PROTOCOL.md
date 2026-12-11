# Temporary HID RGB protocol

Owner-verified on the target described in HARDWARE.md. Not a vendor specification. InputFX served as a research reference; upstream revision and licensing remain to be verified.

| Offset (decimal) | Length | Value |
|---|---:|---|
| 0 | 1 | 09 (report ID) |
| 1–7 | 7 | 08 00 00 01 00 7A 01 |
| 8–385 | 378 | 126 RGB triples |
| 386–519 | 134 | Zero padding |

Slot i occupies offsets 8+3*i through 10+3*i. Channels are integer bytes 0–255 in RGB order. Unknown header semantics must remain unknown until independently verified.

```python
def packet(frame):
    if len(frame) != 126:
        raise ValueError("Invalid slot count")
    data = bytes(v for rgb in frame for v in rgb)
    if len(data) != 378:
        raise ValueError("Invalid RGB payload")
    return bytes.fromhex("09 08 00 00 01 00 7A 01") + data + bytes(134)
```

Enumerate with hidapi; filter revision, product, usage page/usage, interface and COL07 path. Require one candidate. Open selected path, call send_feature_report, require return value 520. One frame expires after approximately two seconds on the tested unit; built-in lighting resumes. Refresh unchanged frames at 0.75 seconds, subject to scheduler delays. Target 10/20/30 FPS. Stop engine, release audio and close HID on errors. No custom driver or elevated privileges intended.

No firmware writes, EEPROM changes, arbitrary report fuzzing or unverified collection writes. Hardware research requires separate branches and documented evidence. Automated tests must check exact length/header, RGB ordering, first/last offsets, zero padding and rejection of invalid input without opening HID.
