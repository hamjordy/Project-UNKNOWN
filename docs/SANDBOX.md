# UNKNOWN LAB Sandbox — Phase 10

Phase 10A introduced a fail-closed Docker policy planner. Phase 10B adds a supervised runner helper, but deliberately does not expose it through the HTTP API.

## Runtime controls
- Execution is disabled unless explicitly enabled by the caller.
- Container image must be pinned to an immutable SHA-256 digest and already present locally.
- Container network disabled; read-only root filesystem.
- All Linux capabilities dropped; no-new-privileges enabled; non-root UID/GID.
- Bounded memory, CPU, PID count, tmpfs, host wall-clock duration and captured stdout/stderr.
- Draft source is mounted read-only. No host credentials, home directory, Docker socket or writable application directory is mounted.
- Docker is invoked with an argv list and shell disabled. A unique container name is assigned and forced removal is requested in a finally block; Docker --rm is a secondary cleanup mechanism.

## Current limitations
The runner is an internal Python helper only. There is no API endpoint, user interface, authentication integration, job persistence, or real Docker integration test yet. CI uses mocked processes; it does not prove that Docker or the container isolation is available or correctly configured on a user's machine.

Deploy only on a trusted host with Docker configured for Linux containers. Keep execution disabled until an operator reviews the exact image digest and tests the host configuration. Remote access is not production-ready.

Never expose a Docker socket or remote Docker daemon to agents. Never mount host home directories, credentials, Docker socket or writable application directories into an untrusted container.
