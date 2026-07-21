.PHONY: db-up db-down migrate api worker test test-integration frontend frontend-e2e verify-release

LOCAL_DATABASE_URL ?= postgresql+asyncpg://cricverse:cricverse@localhost:5432/cricverse

db-up:
	docker compose up -d --wait postgres

db-down:
	docker compose down

migrate:
	CRICVERSE_DATABASE_URL=$(LOCAL_DATABASE_URL) CRICVERSE_MIGRATION_DATABASE_URL=$(LOCAL_DATABASE_URL) python -m alembic upgrade head

api:
	python -m uvicorn backend.gateway.main:app --reload

worker:
	python -m backend.tools.worker

test:
	pytest -q

test-integration:
	CRICVERSE_DATABASE_URL=$(LOCAL_DATABASE_URL) CRICVERSE_TEST_DATABASE=1 pytest -q backend/tests/test_postgres_integration.py

frontend:
	cd frontend && npm run build

frontend-e2e:
	cd frontend && npm run test:e2e

verify-release: migrate test test-integration frontend frontend-e2e
