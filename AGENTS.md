# Coding agent instructions

Read README, docs/HID_PROTOCOL.md, docs/ARCHITECTURE.md, docs/TESTING.md, SECURITY.md and ROADMAP. Work on feature branches; never overwrite owner changes. English documentation and commit messages.

- Exact verified target and 520-byte report only. No undocumented HID commands, firmware writes or side-strip experiments on stable branch.
- Preserve 126 slots, 98 mapped keys, 28 unmapped black and 134 zero padding. Maintain layout and schema compatibility.
- Explicit independent session-scoped capture opt-ins. No audio recordings, keystroke logs, telemetry or credentials. Keep configuration paths local.
- Tk calls on owning thread; one HID owner; release streams/handles on stop, exit and error.
- Unit tests must not access physical HID/audio/keyboard state. Use mocks and synthetic input; distinguish observations from assumptions.
- Preserve Spanish mode identifiers (persisted values); add migration before renaming.
- Do not publish, tag, change license, force-push or add secrets without owner approval.

Next milestone v0.14: tray, reversible per-user startup, single instance and safe shutdown; preserve existing effects and Smart Profiles. Test on Windows before marking stable. Report tests actually run and limitations.
