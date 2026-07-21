# Development guide

## First local setup

```bash
cp .env.example .env
make db-up
make migrate
pip install -e '.[dev]'
cd frontend && npm install
```

Run the API with `make api`, the frontend with `cd frontend && npm run dev`, and one queued worker job with `make worker`.

The local `compose.yaml` is PostgreSQL only. It exists to exercise the same PostgreSQL features used by Supabase; it is not a replacement production stack.

## Environment variables

| Variable | Required in production | Meaning |
| --- | --- | --- |
| `CRICVERSE_DATABASE_URL` | yes | Async SQLAlchemy database URI. |
| `CRICVERSE_MIGRATION_DATABASE_URL` | when migration role differs | Privileged Alembic URI. |
| `CRICVERSE_OPERATOR_TOKEN` | yes | Bearer token for admin job and review routes. |
| `CRICVERSE_CORS_ORIGINS` | yes | Comma-separated public frontend origins. |
| `CRICVERSE_ENVIRONMENT` | yes | Set to `production` in deployed services. |
| `CRICVERSE_DATA_DIR` | worker | Directory containing YAML during an ingest. |
| `CRICVERSE_PLAYER_METADATA_FILE` | worker | Checked-in JSON metadata snapshot path. |

Do not commit `.env`. `.env.example` is the documentation-safe template.

## Where to put new code

- A new HTTP field or response: define/adjust the Pydantic contract, then the gateway route, then a feature service test.
- A new canonical fact: add a model and Alembic migration, teach the parser/ingestor to persist it, and add parser plus integration tests.
- A new derived metric: place its calculation in an owning feature, version its output, add a rebuild job if it is materialised, and consume it through a service rather than copying SQL elsewhere.
- A new UI capability: add a view or a focused reusable component, expose a method in `services/api.ts`, and add a browser flow test.

Never create an engine outside `backend/db_handler/session.py`. Never add direct database calls from a Vue component. Never turn a job into an HTTP request handler.

## Test matrix

| Command | Protects |
| --- | --- |
| `make test` | Fast unit/API contract tests. |
| `make test-integration` | PostgreSQL schema/session integration. |
| `make frontend` | Vue type checking and production bundle. |
| `make frontend-e2e` | Public browser flows with mocked API boundaries. |
| `make verify-release` | Full release gate. |

Add tests beside the existing layer: parser tests for YAML shapes, feature tests for deterministic business rules, integration tests for real database behaviour, and Playwright tests for user-visible workflows.

## Migration discipline

1. Change models.
2. Create a named Alembic revision under `backend/db_handler/alembic/versions/`.
3. Test upgrade from a blank PostgreSQL database.
4. Verify repeatability and a downgrade plan where practical.
5. Deploy the revision as a release step before code that depends on it.

Avoid manual Supabase changes. If an emergency database repair is unavoidable, immediately capture it in an Alembic revision and rehearse it on staging.
