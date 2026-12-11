# Contributing and release process

main holds reviewed baseline/release candidates; develop is integration; feature/<topic>, fix/<topic> and research/<topic> are short-lived branches. Keep hardware research separate. Never force-push shared branches. Use pull requests and small commits; document expected behavior, test results and risk. Protect main when the owner configures rules.

Use Windows for interactive tests and Python virtual environments. Run syntax checks and deterministic tests. Preserve v0.13 archive layout until tested migration. English documentation, comments and commit messages; preserve Spanish UI identifiers until deliberate localization. Exclude local JSON and virtual environments.

Tag only accepted commits after updating changelog and documenting limitations. Plan Windows CI with compilation/unit tests, PyInstaller, Inno Setup, SHA-256 checksums and draft release artifacts. Pin action revisions/dependencies after review. Do not publish binaries automatically before owner approval. Do not claim code signing until a signing process exists. Manual hardware acceptance is required for release promotion. Keep rollback archive and document migration/uninstall.
