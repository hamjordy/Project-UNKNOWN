# UNKNOWN ACTION — Phase 9

Phase 9 introduces a deliberately narrow local action workflow.

## Supported operation

The only allowlisted operation is `create_workspace`. It creates one empty
directory with a simple name beneath the configured `UNKNOWN_WORKSPACE_PATH`
(default: `./workspace`). It does not create files, run programs, invoke a
shell, access the network, or modify existing directories.

## Workflow

1. Submit a proposal. It is stored as `pending_approval`.
2. Explicitly approve or reject it through the review endpoint.
3. Execution is separately gated by `UNKNOWN_ENABLE_LOCAL_ACTIONS=true`.
4. A successful execution changes the status to `executed` and records an audit event.
5. The same proposal cannot be executed twice.

Execution is disabled by default. Keep the API bound to localhost and do not
expose it to an untrusted network. The current review endpoint records an
approval decision but does not authenticate the human identity; production
remote use is blocked pending authentication, authorization, CSRF protection,
and device-level trust controls.

No arbitrary command, code, deletion, external communication, purchase,
account change, publishing, or deployment action is supported.
