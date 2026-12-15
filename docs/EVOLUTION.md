# UNKNOWN EVOLUTION

Phase 8 introduces a controlled proposal and review ledger.

1. Submit an improvement proposal.
2. Record an evaluation result from an isolated test process.
3. A proposal becomes eligible for human approval only when tests pass and its score is at least 80/100.
4. A human explicitly approves or rejects it.
5. Every transition is written to an append-only audit trail.

API:
- `POST /evolution/proposals`
- `GET /evolution/proposals`
- `GET /evolution/proposals/{proposal_id}`
- `POST /evolution/proposals/{proposal_id}/evaluate`
- `POST /evolution/proposals/{proposal_id}/review`
- `GET /evolution/proposals/{proposal_id}/audit`

Important boundaries:
- Evaluation records are assertions supplied by a caller; this API does not itself run tests or verify a CI result.
- Approval is a recorded human decision, not an automatic code merge.
- No source code, policy, permissions, production configuration, or deployment is changed.
- High/critical-risk proposals remain subject to the same explicit review gate; a future security layer should require stronger approval for those categories.
