# Architecture

## System shape

CricVerse is a modular monolith, not a distributed microservice system. It has a single deployable Python backend and a separate static Vue frontend. Modules are code boundaries with explicit ownership; they may later be extracted only if operational evidence justifies it.

```text
Browser
  └─ Vue routes, views and reusable UI components
       └─ /api/v1
            └─ FastAPI gateway
                 ├─ public analytics routes
                 ├─ protected operator routes
                 └─ feature services
                      └─ SQLAlchemy repositories/models
                           └─ PostgreSQL schemas

Operator submits JobRun ──► worker claims one job ──► pipeline/analytics writes
```

## Backend layers

| Layer | Location | May do | Must not do |
| --- | --- | --- | --- |
| Platform | `backend/platform/` | Configuration, common errors, structured events, durable job state | Contain cricket feature rules |
| Database | `backend/db_handler/` | Engine/session creation, models, Alembic migrations | Expose HTTP or make feature decisions |
| Gateway | `backend/gateway/` | Routes, Pydantic input contracts, authentication guard, HTTP error translation | Recompute analytics or parse source files |
| Features | `backend/features/<feature>/` | Business rules and table reads/writes owned by that feature | Create engines/sessions or call another feature's tables directly when a service function exists |
| Tools | `backend/tools/` | Process entry points such as the worker | Add business rules |

### Feature ownership

| Feature | Reads | Writes | Entry points |
| --- | --- | --- | --- |
| `pipeline` | `data/*.yaml` | `raw_staging`, `core` | `ingest` job |
| `player_metadata` | checked-in JSON snapshot | `core.source_identities`, candidate/review records | `import_player_metadata_file`, `propose_metadata_candidates` jobs |
| `identity_resolution` | canonical players, aliases, provider identities | candidates, resolutions, aliases, review state | protected admin routes |
| `prm_engine` | deliveries and innings | `analytics_core` PRS tables | `recompute_prs` job, player/PRS read services |
| `venue_profiler` | canonical matches/innings | venue profile tables | `recompute_venues` job |
| `player_hub` | canonical facts and PRS | none currently | player public route |
| `tactical_xi`, `fantasy_assist`, `claim_tester` | sibling service outputs and canonical analytics | no duplicate PRS facts | public POST routes |

## Frontend layers

| Location | Role |
| --- | --- |
| `frontend/src/router/` | URL-to-view mapping only |
| `frontend/src/views/` | Page composition and route state |
| `frontend/src/components/analytics/` | Generic chart presentation |
| `frontend/src/components/inputs/` | Entity lookup and fixture-selection controls |
| `frontend/src/components/navigation/` | Application shell navigation |
| `frontend/src/components/prm/` | PRM-specific presentation |
| `frontend/src/components/search/` | Global search interaction |
| `frontend/src/services/api.ts` | The only browser HTTP client boundary |

Views consume public response contracts. They must not calculate canonical cricket facts, manufacture values when a response is empty, or know database identifiers beyond the IDs returned by the API.

## Request lifecycle

1. Vue calls a method in `services/api.ts`.
2. FastAPI validates input and injects a single `AsyncSession`.
3. The route delegates to a feature service.
4. The service reads precomputed analytics or canonical facts and returns a typed result.
5. Middleware attaches an `X-Trace-Id`; domain failures become a stable JSON error with that trace ID.

## Write lifecycle

HTTP requests submit durable `app_state.job_runs` records. They do not ingest YAML or recompute analytics. The worker claims one queued record using a row lock, changes it to `running`, invokes the matching feature operation, then records `completed` or `failed` with timestamps and failure detail.

This separation keeps long-running data work recoverable and prevents a browser request from timing out halfway through a rebuild.
