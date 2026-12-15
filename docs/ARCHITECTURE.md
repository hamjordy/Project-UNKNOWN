# UNKNOWN Architecture Decision Record — v0.1

## Deployment topology
- **Local node:** Windows host runs the local API, local model runtime, workspace and sandbox.
- **Cloud node:** optional hosted workers and PostgreSQL for remote access and durable synchronization.
- **Android client:** authenticated companion; it never receives direct database credentials.
- **Windows client:** desktop control center using the same API contracts.

## Local-first data flow
1. A client submits a command or event to the local API.
2. Core validates the schema and authenticated identity (authentication is a later milestone).
3. Policy engine classifies the proposed operation.
4. Event journal records the decision and outcome.
5. Approved internal work is dispatched to an isolated worker (future phase).
6. A future sync worker uploads only selected, encrypted records.

## Autonomy model
Autonomous inside a provisioned sandbox: planning, analysis, internal memory indexing,
experiments, code generation, and test execution.

Explicit authorization required: external communication, purchases, account changes,
deletion, publishing, deployments, privileged OS changes, sensitive-file access, and
high-impact actions.

Model-generated code is untrusted until reviewed and tested. Agents cannot grant
themselves new permissions.

## Resilience
- SQLite is the local source of truth in Phase 1.
- Cloud synchronization will be asynchronous and idempotent.
- Local operation must continue when internet access is unavailable.
- Secrets are never stored in source control or Android client builds.

## Security baseline
- Bind local development API to 127.0.0.1.
- Require TLS and device authentication before remote access.
- Use least-privilege identities for workers.
- Separate sandbox filesystem and process identity.
- Record policy decisions and deployments in an audit journal.
- Require signed updates and rollback support before production rollout.
