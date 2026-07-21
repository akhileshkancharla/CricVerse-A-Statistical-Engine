# Operations and deployment runbook

This is the hand-off checklist for turning the repository into a working public analytics service. Do the steps in order. A frontend deployment without ingestion will load correctly but will intentionally show empty analytics states.

## 1. Provision the database

Create one Supabase project for the target environment. Use PostgreSQL only; do not create tables, functions, policies, triggers or views from the Supabase dashboard.

Create two database credentials:

1. **Migration credential** — owns the four CricVerse schemas and can apply Alembic revisions.
2. **Runtime credential** — can read/write only the tables needed by the API and worker.

Store the direct PostgreSQL connection URI as `CRICVERSE_DATABASE_URL`, converting its scheme to `postgresql+asyncpg://`. If the migration role differs, place its URI in `CRICVERSE_MIGRATION_DATABASE_URL`.

Set these production secrets in the host secret manager, never in Git:

```dotenv
CRICVERSE_DATABASE_URL=postgresql+asyncpg://…
CRICVERSE_MIGRATION_DATABASE_URL=postgresql+asyncpg://…
CRICVERSE_OPERATOR_TOKEN=<long random secret>
CRICVERSE_CORS_ORIGINS=https://<your-frontend-domain>
CRICVERSE_ENVIRONMENT=production
CRICVERSE_DATA_DIR=data
CRICVERSE_PLAYER_METADATA_FILE=data/reference/sportsmonk-players.json
```

Apply the schema exactly once per release:

```bash
alembic upgrade head
```

Confirm all four schemas exist: `raw_staging`, `core`, `analytics_core`, and `app_state`.

## 2. Build the canonical data set

The correct data flow is deliberately conservative:

```text
Cricsheet YAML ──ingest──► core players/matches/deliveries ──recompute──► analytics
Checked-in provider JSON ──import──► external identities ──review──► approved metadata links
```

Do not import old computed statistics. PRS, venue profiles, recommendations and claims must be rebuilt from deliveries.

### Submit a job

Replace the values below before use. Each worker invocation claims and executes one queued job, so run it again for the next job.

```bash
curl --fail-with-body \
  -H "Authorization: Bearer $CRICVERSE_OPERATOR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"job_type":"import_player_metadata_file","payload":{"path":"data/reference/sportsmonk-players.json"}}' \
  https://<api-domain>/api/v1/admin/jobs

python -m backend.tools.worker
```

Use the same request shape for the remaining jobs:

| Order | Job type | Payload | Why |
| --- | --- | --- | --- |
| 1 | `import_player_metadata_file` | `{ "path": "data/reference/sportsmonk-players.json" }` | Stores provider records with provenance; creates no merge. |
| 2 | `ingest` | `{ "directory": "data" }` | Parses each YAML file independently and quarantines malformed input. |
| 3 | `recompute_prs` | `{}` | Writes versioned batting/bowling PRS and pressure splits. |
| 4 | `normalize_reference_data` | `{}` | Merges controlled source-name venue/team aliases before downstream recomputation. |
| 5 | `recompute_venues` | `{}` | Writes venue profiles from canonical innings. |
| 6 | `propose_metadata_candidates` | `{}` | Creates review tasks for exact normalized-name candidates only. |

Check each result at `GET /api/v1/admin/jobs/{job_id}` with the same bearer token. A failed source file is a validation finding, not a reason to discard the entire run.

### Map player metadata safely

`GET /api/v1/admin/identity-reviews` lists unresolved provider records. For every approved match, call:

```text
POST /api/v1/admin/identity-reviews/{source_identity_id}/resolve
{
  "player_id": "<canonical core.players UUID>",
  "reviewer": "<operator name>",
  "rationale": "matched provider record to Cricsheet identity using …"
}
```

Never approve an uncertain same-name player. Leave it unresolved. Once approved, the PRM API can display the provider portrait, role and styles beside the delivery-derived score.

Two audited, operator-only curation commands support the intentionally reviewed popular-player tranche. Run their dry-run output first and retain it with release evidence:

```bash
python -m backend.tools.apply_curated_player_metadata
python -m backend.tools.apply_popular_initial_surname_metadata --limit 100
```

Only after review, rerun the relevant command with `--apply`. These tools leave ambiguous identities unresolved and record each applied mapping as an immutable reviewed decision.

## 3. Validate before public access

Run these checks against the release candidate:

```bash
make verify-release
curl --fail https://<api-domain>/health
```

Then verify in the browser:

1. Search finds a canonical player and venue.
2. A player page returns career data and PRS after recomputation.
3. PRM shows only derived scores and a non-zero pressure sample.
4. A resolved player shows provider metadata; an unresolved player does not claim provider metadata.
5. Venue, Tactical XI, Claim Tester and Fantasy return either evidence-backed output or an explicit empty/inconclusive state.

Keep migration output, ingestion run summaries, PRS version, identity-review decisions and validation findings as release evidence.

## 4. Deploy the services

### Recommended topology

- **Frontend:** Cloudflare Pages. Build command: `cd frontend && npm ci && npm run build`; publish directory: `frontend/dist`; set `VITE_API_BASE_URL=https://<api-domain>/api/v1`.
- **API:** Docker web service from the root `Dockerfile`. Start command: `uvicorn backend.gateway.main:app --host 0.0.0.0 --port $PORT`.
- **Worker:** a controlled one-job run using `Dockerfile.worker` and `python -m backend.tools.worker`. It includes the checked-in source snapshot for the initial release. Do not run ingestion inside HTTP requests.
- **Database:** Supabase PostgreSQL. It is storage, not the source of schema migrations or business logic.
- **Source storage:** the first release worker image carries the versioned repository corpus. Move the corpus to object storage such as Cloudflare R2/S3 before it outgrows image builds, then mount or download it before an ingest job. The public API does not require the corpus after ingestion.

### Hosting decision

Cloudflare Pages is a good free host for the static Vue frontend. Render is good for a preview API, but it is not the right fully-free production solution for this architecture: the worker must be reliable and persistent, while free background-worker availability is restricted. Use a paid Render worker, Railway/Fly/VPS worker, or another durable container host for production. Supabase Free is suitable for a demo only; use a paid project for an always-on public service.

The committed root `render.yaml` creates the Render API service with `/ready`, secret placeholders, and an Alembic pre-deploy step. It intentionally does not define a worker: the current worker claims one job and exits, so configuring it as an always-on service would be incorrect. The supplied `deploy/compose.production.yml` is suitable for a single-server proof-of-concept. For internet-facing production, put the API behind HTTPS, use host-managed secrets, and run migrations as a release task rather than at web-server startup.

## 5. Remaining implementation work

These are the concrete items still needed for a fully operated public release:

1. Build a protected operator identity-review screen over the existing review API; it should show candidate evidence and require a rationale.
2. Add an object-storage adapter and source-manifest registration for remote YAML ingestion, replacing deployment-local corpus mounts.
3. Schedule worker jobs and add retry/backoff monitoring; alert when an ingestion run or analytics recomputation fails.
4. Add PRS v1 backtesting approval and a release sign-off process before presenting scores as authoritative.
5. Add authentication/rate limiting before opening operator endpoints beyond a small trusted team.
6. Add backups, restore rehearsal, error monitoring and a domain/HTTPS configuration.
7. Create a separate staging Supabase project and deploy every migration/ingest/recompute cycle there before production.
8. Add a durable queued-job scheduler, retry/backoff monitoring, and a remote-corpus adapter before treating job execution as continuously operated production infrastructure.

Until the corpus is ingested and the analytics jobs complete, empty user-facing states are expected behaviour—not a frontend error.
