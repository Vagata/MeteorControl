# Macro Studio 0.15 — initial preview

This is a deliberately bounded first iteration for ordinary Windows desktop productivity. No firmware changes, global remapping, keyboard recorder, application launcher, unattended loops or automatic game actions are implemented. The JSON editor supports text, a modifier/key combination and waits; import/export is explicit and never executes a file.

Select a target executable (Notepad is the default), edit or import a macro, explicitly enable it for this session, switch to that application and press Ctrl+Alt+F11 once. Release the chord promptly. Ctrl+Alt+F12 disables macros. The trigger checks only the configured chords; it does not suppress them and may conflict with the target application. Playback stops on foreground change or a deadline; an input batch already submitted to Windows cannot be recalled. Windows integrity restrictions apply. Do not use in applications that prohibit synthetic input. No attempt is made to bypass these restrictions. The application does not distinguish physical keyboards.

Macro files are limited to 40 actions, 500 characters per text action, 3 seconds per wait and 15 seconds total waits. The enabled plan is a snapshot; re-enable after editing. No capture or enable state is persisted. Existing v0.14 startup registry entries remain unchanged until explicitly reconfigured. Test in Notepad first: text, Ctrl+A, delay, import/export, disabled trigger, focus change, emergency stop during wait, RGB/tray continuity. CI tests validation only, not Windows input injection. Avoid sensitive data in exported macros and do not commit personal macros.

Future stages: structured visual editor, configurable shortcuts, safe explicit recording, remapping and launcher after separate design review.
