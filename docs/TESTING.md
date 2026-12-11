# Testing and acceptance

## Evidence register
Owner reported v0.10 Reactive/Ripple working and v0.11 audio working (not an exhaustive per-mode matrix). v0.12 passed seven checks: Caps/Num indicators, indicators with Audio Spectrum, idle dimming, mouse wake, Esc priority color, welcome animation and persistence. Night scheduling was not explicitly tested. v0.13 has not yet been explicitly accepted.

## Automated checks (no physical device)
Compile Python modules; validate map schema, 126 slots, 98 unique mapped keys, 28 unmapped; test packet header, size, RGB positions and padding; test profile validation, executable normalization, FFT synthetic silence/tone/stereo, bounded color outputs, fade endpoints and idle/night overlap. Mock HID and Windows APIs. A passing CI run does not certify hardware.

## Manual acceptance matrix
| Area | Expected result |
|---|---|
| USB start/stop | Only target changes; original effect resumes |
| Mapping | Every mapped slot highlights correct key |
| RGB editor | Paint, drag, save/load, brightness and FPS |
| Reactive | Permission gates polling; key decay and ripple |
| Audio | Five modes respond; silence fades; stop releases stream |
| Locks | Correct colors over audio and priority |
| Idle/night | Fade out, wake, midnight interval, overlap, Off |
| Profiles | Discover processes, associate JSON, Alt+Tab, default, fade |
| Edge cases | Missing JSON, own window, calibration, rapid switches |
| Restart | Rules/session persist; permissions and auto-switch remain off |
| Failure | USB disconnect stops safely; no orphan capture |
| Normal keyboard | Typing, media knob and side controls still work |

v0.13 gate: execute seven Smart Profiles checks (process discovery, two rules, Alt+Tab, smooth transitions, default recovery, Reactive/Audio compatibility, persistence) plus missing profile and disabled automation. Record Windows/Python versions, revision, expected/observed and result.

v0.14 gate: tray hide/show, stop/quit, no duplicate instance or worker, reversible startup opt-in, no unattended capture, suspend/resume and shutdown. Check CPU usage and HID cleanup on Windows. Do not claim tests executed if only planned.
