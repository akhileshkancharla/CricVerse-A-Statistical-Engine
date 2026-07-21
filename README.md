# CricVerse

CricVerse is a code-owned cricket analytics platform. It is a modular monolith: one Vue 3 public application talks to one FastAPI gateway, while feature services and a separate worker process build analytics from canonical cricket events.

## Architecture

```text
Vue 3 frontend
    │  public /api/v1 contracts
    ▼
FastAPI gateway ──► PostgreSQL / Supabase
    │                    ├─ raw_staging: sources, runs, quarantine
    │                    ├─ core: canonical cricket facts and identities
    │                    ├─ analytics_core: PRS, venue and recommendation outputs
    │                    └─ app_state: durable job state
    ▼
one-job worker ──► ingestion, metadata import, analytics rebuilds
```

The gateway owns HTTP concerns only: contracts, validation, errors, trace IDs and protected operator endpoints. Feature services own their own derived tables. The database stores data; it contains no hand-maintained dashboard logic, triggers, or hidden migrations.

## Source and identity policy

- Cricsheet YAML in `data/` is canonical for matches, innings and deliveries.
- `data/reference/sportsmonk-players.json` is a provider metadata snapshot. It supplies portraits, roles and styles only after an auditable reviewed mapping to a canonical Cricsheet player. Curated mapping commands are explicit, deterministic review operations; there is no runtime fuzzy merge.
- Historical database backups are excluded from Git and runtime. Keep them only in access-controlled external archival storage if retention is required; the application neither imports nor queries them.
- Name matching never silently merges databases. Import → candidate proposal → human identity resolution is mandatory.

## Repository layout

| Location | Responsibility |
| --- | --- |
| `frontend/` | Vue app, routes, API client, browser tests and deploy image |
| `frontend/src/components/analytics` | Reusable data visualisation components |
| `frontend/src/components/inputs` | Entity autocomplete and fixture context controls |
| `frontend/src/components/decision` | Recommendation and risk presentation |
| `frontend/src/components/navigation` | Application navigation |
| `frontend/src/components/prm` | PRM-only score presentation |
| `backend/gateway/` | FastAPI routes, API schemas and dependency wiring |
| `backend/features/` | Pipeline, PRM, venue, player, tactical, claim and fantasy services |
| `backend/db_handler/` | SQLAlchemy models, sessions and Alembic migrations |
| `backend/platform/` | Settings, jobs, errors and shared infrastructure |
| `data/` | Canonical YAML source corpus and checked-in reference data |
| `docs/` | Feature reference, architecture and operations runbooks |
| `deploy/` | Production compose definition |
| `render.yaml` | Render API blueprint with secret placeholders and a migration release step |
| `Dockerfile.worker` | One-job worker image that includes the checked-in source snapshot |

## Local start

```bash
cp .env.example .env
make db-up
make migrate
make api
```

In another terminal:

```bash
make worker
cd frontend && npm install && npm run dev
```

The frontend is served at `http://localhost:5173`; FastAPI is at `http://localhost:8000`.

## Data activation sequence

1. Submit `import_player_metadata_file` and run one worker.
2. Submit `ingest` for `data/` and run workers until queued ingestion is complete.
3. Submit `recompute_prs`, `normalize_reference_data`, then `recompute_venues`.
4. Submit `propose_metadata_candidates`.
5. Review and explicitly resolve provider-to-canonical-player mappings. The curated popular-player tools may be used only after inspecting their dry-run report.

See [Operations and deployment](docs/runbooks/OPERATIONS_AND_DEPLOYMENT.md) for exact ordering, environment variables, verification, incident-safe reruns and hosting guidance. See [Features](docs/architecture/FEATURES.md) for public feature behaviour.

## Verification

```bash
make verify-release
```

This runs migrations, backend tests, PostgreSQL integration, production frontend build and Playwright browser flows.

## Deployment

The deployable public release is the API on Render and the static frontend on Cloudflare Pages. The browser tab is intentionally branded as **CricVerse — Cricket Intelligence** and uses the repository-owned cricket-ball mark at `frontend/public/cricverse-mark.svg`; it has no third-party icon dependency.

Use [the release runbook](docs/runbooks/RELEASE_RUNBOOK.md) for the exact dashboard steps. `render.yaml` is safe to commit because it contains placeholders only; add the database URLs and allowed Cloudflare origin in Render's secret UI. The checked-in worker image is for controlled one-job runs, not a continuously polling service.
