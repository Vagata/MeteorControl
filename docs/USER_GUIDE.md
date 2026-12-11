# User guide

Install 64-bit Python on Windows with Tkinter, use a virtual environment and follow README after source import. Use wired USB and close competing RGB controllers. Administrator access and firmware flashing are not intended.

## RGB Studio
Select a mode and click Activar RGB. Paint individual keys or drag across them, adjust brightness, period and FPS. Save/load JSON profiles. Calibration highlights one slot at a time; it does not change firmware. Stop RGB before unplugging; native lighting normally returns after the temporary override expires.

Reactive and Ripple require separate global key detection opt-in. Polling may miss short presses or special keys; Fn is not reliably available and numpad Enter is not distinguished. Fire, Rain and Matrix are procedural modes.

## Audio Studio
Install NumPy and PyAudioWPatch, play audio, refresh outputs, select the current Windows playback endpoint and enable local capture. Start with gain 12, smoothing 0.45, threshold 0.002, brightness 80%, 30 FPS. Spectrum uses 20 frequency bands; Bass Pulse follows lows; VU Meter represents stereo levels; Music Wave modulates a color wave; Frequency Zones uses low/mid/high regions. Exclusive ASIO output may not appear in WASAPI loopback. Disable capture when not needed.

## Smart Keyboard
Configure lock indicators, idle timeout, night hours, welcome animation and priority colors. Active lock indicators override priority colors. Idle and night use the lower brightness factor when both apply; calibration and Off bypass smart overlays. Session persistence is optional.

## Smart Profiles (experimental)
Save two different JSON profiles. Choose an executable using Procesos activos or Buscar EXE. Associate each with a JSON profile, choose an optional default and set fade duration. Enable auto-switch and RGB, then Alt+Tab between applications. Without a default, the snapshot captured when enabling automation is the fallback. Rules persist, but automation is off on launch.

## Troubleshooting
No device: confirm wired mode, target identifiers, one matching unit and no competing controller. No audio: check endpoint, opt-in and shared-mode output. No reactive response: enable input opt-in and test a regular letter. No profile switch: check foreground executable, path validity and auto-switch/RGB status. Stop on HID errors; never test arbitrary reports. Keep the last working version. Report version, reproduction steps and sanitized errors only.
