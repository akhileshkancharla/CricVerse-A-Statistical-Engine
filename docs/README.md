# CricVerse documentation index

Read these documents in this order when returning to the project after a long gap.

1. [Architecture](architecture/ARCHITECTURE.md) — boundaries, ownership and request/data flows.
2. [Data model and identity](architecture/DATA_MODEL.md) — schemas, canonical facts, provenance and human review.
3. [Feature catalogue](architecture/FEATURES.md) — what every public workflow promises and does not promise.
4. [API reference](architecture/API_REFERENCE.md) — public and operator contracts.
5. [Development guide](runbooks/DEVELOPMENT.md) — local setup, code-placement rules and tests.
6. [Operations and deployment](runbooks/OPERATIONS_AND_DEPLOYMENT.md) — first data activation and production hosting.
7. [Release runbook](runbooks/RELEASE_RUNBOOK.md) — a repeatable release check.

## Important terminology

- **Canonical** means derived from Cricsheet match events and stored in `core`.
- **Provider metadata** means the checked-in JSON snapshot. It is supplementary and never becomes a match fact.
- **Resolution** means a human-approved link between one provider identity and one canonical player.
- **PRS** is the versioned Pressure Resistance Score. Its version and sample size travel with every output.
- **Gateway** means FastAPI HTTP code. **Worker** means the separate one-job command that writes data and analytics.
