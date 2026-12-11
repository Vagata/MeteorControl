# Meteor Control

An unofficial Windows RGB configuration utility for the Forgeon Meteor 98-key mechanical keyboard. The project uses a reverse-engineered, temporary HID lighting protocol; it does not install firmware or require a custom device driver.

**Status:** v0.12 has passed seven owner-reported acceptance checks. v0.13 (Smart Profiles) is an experimental baseline awaiting explicit acceptance testing. The repository is being initialized; application source must be imported from the original v0.13 archive before running the instructions below.

## Compatibility

- Windows 10/11 target; Python 3.12 x64 recommended (other versions require testing).
- USB wired mode, VID `258A`, PID `019D`, USB device revision `1004`, product string `StarTec MKGP98 Keyboard`.
- Spanish 98-key layout: 98 mapped LEDs, 28 unused/observationally empty slots out of 126.
- Other Sino Wealth keyboards and wireless modes are not supported or verified merely because identifiers match.

## Features

Per-key RGB painting, saved lighting profiles, static and animated lighting, Reactive/Ripple, Fire/Rain/Matrix, five WASAPI loopback music modes, lock-key indicators, idle and night dimming, welcome animation, priority colors, session persistence, and experimental foreground-application profile switching. Side lighting and knob configuration via USB are not implemented. The physical knob remains usable.

## Quick start (after source import)

```powershell
git clone https://github.com/Vagata/MeteorControl.git
cd MeteorControl
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe meteor_control_v013.py
```

Connect the keyboard in wired USB mode. Close other RGB controllers. Select a lighting mode, then explicitly activate RGB. Stop RGB or exit to allow the keyboard's built-in lighting to resume after its observed timeout. Audio and reactive input require separate opt-in; automation must be enabled each session.

The current application UI uses Spanish labels; project documentation is English. No packaged installer, signed executable or published release is claimed yet.

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Hardware](docs/HARDWARE.md)
- [HID protocol](docs/HID_PROTOCOL.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Testing and acceptance](docs/TESTING.md)
- [Development and release workflow](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md) and [roadmap](ROADMAP.md)
- [Agent instructions](AGENTS.md)
- [Security and privacy](SECURITY.md)

## Attribution and licensing

Independent community project, not affiliated with Forgeon, PcComponentes or Sino Wealth. InputFX served as a protocol research reference; the upstream URL, revision and license remain to be confirmed. See [third-party review](docs/THIRD_PARTY.md). Licensing must be confirmed before distributing the code as open source.
