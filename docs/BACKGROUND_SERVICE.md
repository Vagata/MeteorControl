# Background Service — v0.14 preview

This is a user-session application, not an elevated Windows service. Run meteor_control_v014.py after installing requirements.txt. The v0.13 engine remains unchanged.

The Background Service tab offers close-to-tray (off by default), Windows login startup (off until explicitly enabled), and optional automatic RGB activation (off by default). Login launches with --minimized; the window remains accessible if the tray fails. Ordinary minimize uses the taskbar; the explicit hide button and optional close-to-tray hide the window. Tray actions are passed via a queue to the Tk thread. Loading a profile opens a file picker and disables auto-switch so the manual selection persists. Hiding exits LED calibration. A session-local mutex rejects duplicate v0.14 processes; it cannot detect legacy versions or third-party controllers.

Startup uses HKCU Run and the current interpreter/script or frozen executable. Disable startup before relocating/deleting the project. No admin required. Capture and Smart Profiles automation remain off at launch. Existing session files are reused; background settings are stored in meteor_background.json, excluded from Git.

## Manual acceptance
1. Close all older versions. Start v0.14 and verify tray icon and window.
2. Activate RGB, hide, show, and verify effects continue. Check audio/reactive only after explicit permission.
3. Enable close-to-tray, close window, restore through tray. Disable it and confirm close exits.
4. Use tray start/stop and load a valid profile; verify automatic switching is disabled.
5. Attempt a second v0.14 launch; expect a notification and no duplicate instance.
6. Enable startup, verify Windows Startup Apps, log out/in, verify minimized start and no capture. Disable startup and verify removal.
7. Quit from tray while RGB/audio active; confirm process exits and native lighting resumes.
8. Test USB unplug, sleep/resume, invalid profile and missing tray dependencies. Record issues; no hardware certification until accepted.

CI covers pure configuration, command quoting, icon generation and baseline regression tests. Tray, registry, mutex and physical HID lifecycle still require Windows interactive acceptance. The preview does not install an executable or implement automatic reconnect.
