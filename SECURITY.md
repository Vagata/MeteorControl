# Security and privacy

Current source implements no network transmission, cloud service, telemetry or audio recording. Reactive effects use opt-in global virtual-key polling and transient events; audio effects use opt-in local playback capture and bounded in-memory samples. Neither permission should automatically be re-enabled. Foreground executable inspection uses Windows process metadata, not window contents. Rule files contain absolute paths; keep session/rule/profile files local.

Only send the verified temporary RGB feature report to the exact supported collection. No firmware flashing, arbitrary report fuzzing or privileged services. Validate external JSON, reject incompatible device IDs, handle failures safely. Never commit tokens, logs, serial numbers, instance paths, captures or personal profiles. Report vulnerabilities privately to the repository owner via an available private contact channel. Do not disclose sensitive details in public issues.

Review dependencies and build artifacts before release. Windows binaries are not currently signed. Never instruct users to disable security software. No security audit or broad hardware certification has been performed.
