# Importing the original v0.13 baseline

Use the original five-file archive, not a reconstruction. Before publishing, verify third-party attribution and confirm the owner approves public source publication. Do not copy session files, virtual environments, captures or personal profiles.

Clone the repository, switch to develop, extract the five files into the root and review git status. Stage only meteor_control_v013.py, meteor_core_v013.py, meteor_audio.py, meteor_layout_es_normalized.json and requirements_audio.txt. Commit and push develop. CI then runs six offline regression checks on Windows. The workflow can also be started manually to build a non-signed preview artifact; this is not a release or installer. Actual hardware acceptance is separate.

The original app currently uses paths relative to its module directory; packaging and write access need Windows smoke tests before distribution. The build is a one-directory preview to reduce native dependency issues. Dependency versions and action references are not yet pinned to immutable hashes; review before production releases.

Do not merge to main or tag v0.13 until acceptance and license review are complete. Start v0.14 on a feature branch after source import.
