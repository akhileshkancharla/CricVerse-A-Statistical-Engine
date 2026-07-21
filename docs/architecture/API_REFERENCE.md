# API reference

All analytics routes use `/api/v1`. The API returns JSON. The gateway adds `X-Trace-Id` to every response; include it when investigating an error. Domain errors have `{ "code", "message", "trace_id" }`.

## Health

| Method/path | Purpose |
| --- | --- |
| `GET /health` | Liveness only; does not query PostgreSQL. |
| `GET /ready` | Database readiness probe. |

## Public routes

| Method/path | Inputs | Output purpose |
| --- | --- | --- |
| `GET /api/v1/search?q=` | 2–100 character query | Players, venues and future fixtures. |
| `GET /api/v1/players?q=&limit=` | optional query | Canonical player choices. |
| `GET /api/v1/players/{player_id}` | UUID | Player Hub career/form/PRS view. |
| `GET /api/v1/players/{player_id}/prs` | UUID | One player's versioned PRS summary. |
| `GET /api/v1/prs?q=&limit=` | optional query | PRM directory and resolved metadata. |
| `GET /api/v1/teams` | optional limit | Canonical teams. |
| `GET /api/v1/venues` | optional limit | Canonical venues and city. |
| `GET /api/v1/venues/{venue_id}` | UUID | Versioned venue profile. |
| `POST /api/v1/tactical-xi/recommendations` | `FixtureRequest` | Evidence-backed XI ranking. |
| `POST /api/v1/fantasy/recommendations` | `FixtureRequest` | Scenario fantasy recommendations. |
| `POST /api/v1/claims/evaluate` | claim contract | Measured verdict or `INCONCLUSIVE`. |

`FixtureRequest` requires a team UUID, opposition UUID, venue UUID and 11–30 explicitly selected canonical player UUIDs. The product intentionally does not guess live fixtures or squads.

## Operator routes

Every `/api/v1/admin/*` request requires `Authorization: Bearer <CRICVERSE_OPERATOR_TOKEN>`.

| Method/path | Body | Result |
| --- | --- | --- |
| `POST /admin/jobs` | `{ job_type, payload }` | Creates a queued durable job. |
| `GET /admin/jobs/{job_id}` | — | Returns status, payload summary and failure detail. |
| `GET /admin/identity-reviews` | — | Lists pending provider identity review tasks. |
| `POST /admin/identity-reviews/{identity_id}/resolve` | `player_id`, `reviewer`, `rationale` | Creates one immutable reviewed mapping. |

Supported job types are `ingest`, `import_player_metadata_file`, `propose_metadata_candidates`, `recompute_prs`, `normalize_reference_data`, `recompute_venues`, and `refresh_caches`. The worker, not the route, executes them.
