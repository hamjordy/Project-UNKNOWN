# UNKNOWN CREATOR

UNKNOWN CREATOR currently stores component source drafts for later review. It does not write submitted files into the application filesystem, install dependencies, run code, or deploy components.

## API

- `POST /creator/drafts` stores a draft with a name, purpose and up to 10 files.
- `GET /creator/drafts/{draft_id}` retrieves the stored draft.

Draft paths must be relative POSIX paths and may use only `.py`, `.md`, `.json`, or `.toml`. Hidden directories, traversal segments, duplicate paths and drafts larger than 50 KB are rejected. This is an input-validation boundary, not a complete OS-level sandbox. Actual code execution, dependency installation and deployment are intentionally not part of this phase; a later lab runner must use a separate isolated environment with resource limits and no ambient secrets or network access.
