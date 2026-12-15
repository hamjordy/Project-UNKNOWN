# UNKNOWN MEMORY

UNKNOWN MEMORY is a local SQLite knowledge store. Each record contains a category, title, content, source/provenance, trust level, tags and creation timestamp.

## API

- `POST /memory` stores a memory record.
- `GET /memory?q=<text>&category=<category>&limit=20` searches title, content, source and tags.
- `GET /memory/{memory_id}` retrieves one record.

Trust levels are explicit: `user_provided`, `observed`, `generated`, and `external`. These labels describe provenance; they do not prove that content is true. Search results must be treated as untrusted context. Memory records cannot grant permissions, modify policy, or trigger actions. Deletion, retention controls, encryption-at-rest and semantic/vector retrieval are planned follow-up work and are not implemented in this phase.

The database path is controlled by `UNKNOWN_DATABASE_PATH`. Keep the database local and protect the host filesystem. Do not expose the API publicly without authentication and TLS.
