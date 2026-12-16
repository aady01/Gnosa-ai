.PHONY: up down reset-db migrate revision api-dev worker web-dev lint typecheck \
	test-unit test-integration test e2e api-types web-lint web-typecheck web-test \
	web-format web-build verify

API_DIR = apps/api
WEB_DIR = apps/web

up:
	docker compose up -d --wait

down:
	docker compose down

reset-db:
	docker compose down -v
	docker compose up -d --wait

migrate:
	cd $(API_DIR) && uv run alembic upgrade head

revision:
	cd $(API_DIR) && uv run alembic revision --autogenerate -m "$(m)"

api-dev:
	cd $(API_DIR) && uv run uvicorn app.main:app --reload --port 8000

worker:
	cd $(API_DIR) && uv run arq app.worker.settings.WorkerSettings

web-dev:
	pnpm --dir $(WEB_DIR) dev

lint:
	cd $(API_DIR) && uv run ruff check .
	cd $(API_DIR) && uv run ruff format --check .

typecheck:
	cd $(API_DIR) && uv run mypy app

test-unit:
	cd $(API_DIR) && uv run pytest -m "not integration and not e2e"

test-integration:
	cd $(API_DIR) && uv run pytest -m integration

e2e:
	cd $(API_DIR) && uv run pytest -m e2e

test: test-unit test-integration

api-types:
	cd $(API_DIR) && uv run python -c "import json; from app.main import create_app; print(json.dumps(create_app().openapi()))" > $(WEB_DIR)/openapi.json
	pnpm --dir $(WEB_DIR) exec openapi-typescript openapi.json -o src/lib/api-types.ts

web-lint:
	pnpm --dir $(WEB_DIR) lint

web-typecheck:
	pnpm --dir $(WEB_DIR) typecheck

web-test:
	pnpm --dir $(WEB_DIR) test

web-format:
	pnpm --dir $(WEB_DIR) format:check

web-build:
	pnpm --dir $(WEB_DIR) build

verify: reset-db migrate lint typecheck test e2e api-types
	git diff --exit-code $(WEB_DIR)/src/lib/api-types.ts
	$(MAKE) web-lint web-typecheck web-test web-format web-build
