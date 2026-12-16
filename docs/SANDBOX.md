# UNKNOWN LAB Sandbox — Phase 10

Phase 10A introduced a fail-closed Docker policy planner. Phase 10B added a supervised runner helper. Phase 10C adds a read-only runtime readiness endpoint.

## Runtime status
- `GET /lab/sandbox/status` reports whether execution is disabled, unconfigured, unavailable, missing its local image, or ready.
- When enabled, it checks Docker daemon availability and inspects the exact digest-pinned image.
- It never pulls an image, starts a container, or executes draft code.
- Configure `UNKNOWN_ENABLE_SANDBOX=true` and `UNKNOWN_SANDBOX_IMAGE=registry/name@sha256:<64 lowercase hex>` only after reviewing the image.

## Execution controls
- Container network disabled; read-only root filesystem.
- All Linux capabilities dropped; no-new-privileges enabled; non-root UID/GID.
- Bounded memory, CPU, PID count, tmpfs, host wall-clock duration and captured stdout/stderr.
- Draft source is mounted read-only. No host credentials, home directory, Docker socket or writable application directory is mounted.
- Docker is invoked with an argv list and shell disabled. A unique container name is assigned and forced removal is requested in a finally block.

## Current limitations
The runner is an internal helper only. There is no API execution endpoint, authentication integration, job persistence, or real Docker integration test yet. The status endpoint checks readiness only; it does not prove that the configured image is safe or that isolation is correctly configured on the host.

Deploy only on a trusted host with Docker configured for Linux containers. Keep execution disabled until an operator reviews the exact image digest and tests the host configuration. Remote access is not production-ready.

Never expose a Docker socket or remote Docker daemon to agents. Never mount host home directories, credentials, Docker socket or writable application directories into an untrusted container.
