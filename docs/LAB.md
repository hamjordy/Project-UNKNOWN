# UNKNOWN LAB

UNKNOWN LAB v1 performs static validation only on stored UNKNOWN CREATOR drafts.

- Python: AST syntax parsing (no import or execution).
- JSON/TOML: document parsing.
- Markdown: non-empty check.
- Unsupported types: warning.

API:
- `POST /lab/drafts/{draft_id}/validate`
- `GET /lab/runs/{run_id}`

Every result states `execution_status: not_executed`. This is not a runtime sandbox and does not prove code safe. No source is imported, evaluated, executed, installed, or deployed. A future runtime requires a separately hardened container/VM boundary and explicit policy review.
