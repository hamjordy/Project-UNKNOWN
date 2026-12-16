# UNKNOWN LAB Sandbox — Phase 10

Phase 10 introduces a fail-closed sandbox policy planner. It does **not** yet execute generated code.

## Security defaults
- Execution disabled unless explicitly enabled by the caller.
- Container image must be pinned to an immutable SHA-256 digest.
- Container network disabled; read-only root filesystem.
- All Linux capabilities dropped; no-new-privileges enabled.
- Non-root UID/GID, bounded memory, CPU, PID count and temporary filesystem.
- Draft source is mounted read-only.
- Image pulls disabled at launch; the exact image must already exist locally.

## Current limitation
The planner returns an argument vector only. It never invokes Docker or executes user code. The API does not expose a run endpoint. A later phase must add a supervised runner with hard wall-clock timeout, output limits, container cleanup, platform checks, audit records and security tests before execution can be enabled.

Never expose a Docker socket or remote Docker daemon to agents. Never mount host home directories, credentials, Docker socket or writable application directories into an untrusted container.
