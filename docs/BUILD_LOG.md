# Build Log

Appended after each phase: commands run, results, deviations.

## Phase 0: Preflight
- Platform: Windows 11 (Git Bash / MINGW64). R15 overridden by owner 2026-12-16.
- Tool checks: python 3.13.15, uv 0.11.2, node 24.13.0, pnpm 12.18.0, git 2.45.2,
  docker 29.10.1 (linux engine, running), docker compose v5.8.1. `make` not installed.
- Pulled `pgvector/pgvector:pg18`, `redis:7-alpine`, and (test) `redis:8-alpine`.
- Ports 3000/8000/5433/6380 free. `git init -b main`. Wrote docs/VERSIONS.md.
- Committed: `phase 0: preflight`.

## Phase 1: Repo skeleton and tooling
- Root files: .gitignore, .nvmrc (24), README.md, .env.example, Makefile, docs titles.
- API: `uv init --app --no-package --no-workspace --name gnosa-api --python 3.13`.
  Added runtime + dev deps and optional `providers` extra via `uv add`.
  Configured ruff (E,F,I,UP,B,ASYNC, line-length 100), mypy strict + pydantic plugin,
  pytest (asyncio auto, markers, pythonpath). `uv sync` succeeds without the optional extra.
- Web: `create-next-app` 16.5.1 (. --ts --tailwind --eslint --app --src-dir --import-alias @/* --use-pnpm).
  Renamed package to gnosa-web. `shadcn init -d`, added button card input textarea label tabs
  checkbox badge progress select. Added @tanstack/react-query, zod, openapi-typescript, prettier.
- Checks: `uv run ruff check .` pass; mypy 2.4.1; pytest 9.2.0; `pnpm lint` and `pnpm build` pass.
- Committed: `phase 1: repo skeleton and tooling`.

## Phase 2: Docker Compose
- docker-compose.yml: postgres (pgvector/pgvector:pg18) + redis (redis:7-alpine), name gnosa-ai.
- Deviation: pg18 image requires the data volume mounted at /var/lib/postgresql (not .../data).
  Logged in DEVIATIONS.md.
- `docker compose up -d --wait`: both services healthy.
- Created vector extension; extversion 1.0.0 (>= 0.8.0). Redis `redis-cli ping` -> PONG.
- Copied .env.example to .env (gitignored).
- Committed: `phase 2: docker compose`.

## Phase 3: Backend foundation
- app/core: config (Settings + cached get_settings, provider validators), clock, logging
  (JSON + request_id contextvar), errors (AppError + envelope handler), deps (session dep,
  get_current_user stub).
- app/db: Base with naming convention + UUID/timestamp mixins; lazy async engine/session factory.
- app/main.py: create_app factory, CORS, request-id middleware, error handler, dispose-on-lifespan.
- app/api: health router (db+redis checks, 503 on failure) and /v1 router placeholder.
- Tests: settings, frozen clock, error envelope (unit); /health against Compose (integration).
- Checks: ruff + format pass; mypy strict pass; 8 unit + 1 integration pass.
  Manual: `uvicorn app.main:app --port 8000` + curl /health -> 200 {"status":"ok","db":true,"redis":true}.
- Committed: `phase 3: backend foundation`.
