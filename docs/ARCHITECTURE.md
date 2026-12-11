# Architecture

## v0.13 implementation baseline
The original five-file archive contains meteor_control_v013.py (entry point and SmartApp subclass), meteor_core_v013.py (Tkinter UI, mapping, effects, device transport and smart behavior), meteor_audio.py (optional WASAPI capture and rendering), meteor_layout_es_normalized.json (canonical map), requirements_audio.txt (audio dependencies). Preserve this layout until a tested incremental refactor. UI labels are currently Spanish.

```mermaid
flowchart TD
 A[UI or JSON profile] --> B[126-slot RGB frame]
 C[Opt-in reactive input] --> B
 D[Opt-in WASAPI FFT/RMS] --> B
 E[Foreground application rule] --> A
 B --> F[Welcome, priority, locks, dimming]
 F --> G[Smart Profiles crossfade]
 G --> H[520-byte packet]
 H --> I[COL07 HID feature report]
```

Tkinter schedules rendering with root.after. A PortAudio callback keeps a bounded 4096-sample history, calculates FFT/RMS and publishes the latest result under a lock. Twenty logarithmic bands span 35 Hz to the lesser of 16 kHz and Nyquist; stale samples become silence. Reactive input polls selected Windows virtual keys and holds transient events in memory. GetLastInputInfo provides idle duration; GetKeyState provides lock indicators.

Smart Profiles polls approximately every 250 ms, waits at least 350 ms of stable foreground identity, matches executable basename case-insensitively and applies a validated JSON profile or default/manual snapshot. Own process, unidentified windows and calibration are ignored. Smoothstep RGB crossfade lasts 0–2 seconds. Same-named executables are indistinguishable. Missing profiles report an error. Automation is off on launch.

## Persistence
Schema 1 profiles store device ID, mapped-slot colors, paint RGB, mode, brightness 0–100, period 2–15 s, gamma 1–2.5 and FPS string 10/20/30. Session JSON stores smart settings and priority colors; v0.13 reads meteor_session_v013.json or falls back to v012. Rules in meteor_smart_profiles.json include absolute profile paths. Do not commit these files. Audio and input opt-ins are not restored automatically.

## Target
Separate hardware/protocol, effects/rendering, audio, Windows APIs, profiles, persistence and UI into a package with injectable interfaces. Keep one HID owner; Tk calls only on owner thread. Shutdown: cancel scheduler, stop capture, close handle, persist appropriately. v0.14 should add tray integration and reversible per-user startup; move settings to per-user application data before packaging. Preserve JSON compatibility and test migration. Avoid wholesale refactor.
