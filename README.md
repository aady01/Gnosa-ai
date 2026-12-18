# Gnosa AI

Interview preparation maps grounded in recent interview reports. Upload a resume and a job
description; get resume feedback and a topic-by-topic revision map with evidence and sources.

## Prerequisites

- Docker with Compose v2 (Linux containers)
- Python 3.13+ and [uv](https://docs.astral.sh/uv/)
- Node.js 24+ and pnpm 12
- GNU make (on Windows use Git Bash and run the equivalent commands from the Makefile)

All versions used at build time are recorded in [docs/VERSIONS.md](docs/VERSIONS.md).

## Quick start (fake providers, no keys needed)

```bash
cp .env.example .env
make up          # Postgres (pgvector) on 5433 and Redis on 6380
make migrate
make api-dev     # http://localhost:8000
make worker      # in a second terminal
make web-dev     # http://localhost:3000, in a third terminal
```

Open http://localhost:3000, upload a resume, paste a job description, and follow the progress
panel. The API defaults to `DEV_USER_EMAIL=dev@example.com`; there is no login.

`make` targets run through `uv run` in `apps/api` and `pnpm` in `apps/web`. If `make` is not
installed, copy the matching command from the Makefile.

## Smoke test with curl

```bash
uv run --project apps/api python apps/api/tests/fixtures/make_fixtures.py --out data/

curl -s -X POST http://localhost:8000/v1/resumes \
  -F "file=@data/resume.pdf;type=application/pdf"

curl -s -X POST http://localhost:8000/v1/analyses \
  -H "Content-Type: application/json" \
  -d '{
    "resume_id": "<RESUME_ID>",
    "company": "Acme Robotics",
    "role_title": "Senior Backend Engineer",
    "jd_text": "Acme Robotics is hiring a Senior Backend Engineer to build the next generation of our warehouse robotics platform. You will design and operate Python services, model warehouse data in PostgreSQL, and partner with hardware teams on reliable APIs and event-driven systems. Experience with FastAPI, SQLAlchemy, Postgres, Docker, distributed systems and system design interviews is expected. Familiarity with ML and AI-assisted development tools is a plus."
  }'

curl -s http://localhost:8000/v1/analyses/<ANALYSIS_ID>
curl -s http://localhost:8000/v1/maps/<MAP_ID>
```

Poll the analysis until `status` is `succeeded`, then use its `map_id`.

## Real providers

Edit `.env` and set:

- `LLM_PROVIDER=anthropic` with `ANTHROPIC_API_KEY`, `LLM_MODEL_EXTRACTION` and
  `LLM_MODEL_SYNTHESIS` (confirm current model IDs in the Anthropic docs), or
- `LLM_PROVIDER=gemini` with `GEMINI_API_KEY`, `LLM_MODEL_EXTRACTION` and
  `LLM_MODEL_SYNTHESIS` (install the `providers` extra and confirm current model IDs in
  the Gemini API docs)
- `EMBEDDING_PROVIDER=voyage` with `VOYAGE_API_KEY` and `EMBEDDING_MODEL`
- `SEARCH_PROVIDER=firecrawl` with `FIRECRAWL_API_KEY`

Optional client-side limits are disabled when unset: `VOYAGE_RPM`, `VOYAGE_TPM`, and
`GEMINI_RPM` (also `GEMINI_MAX_RETRIES`, default 3). The observed Voyage free tier is
3 RPM and 10,000 TPM; confirm current limits in the Voyage dashboard/docs and check
`GEMINI_RPM` for your Gemini model in AI Studio before setting them. `EMBEDDING_BATCH_SIZE`
defaults to 64; Voyage's `voyage-4` API allows up to 1,000 texts and 320K tokens per
embedding request. Gemini retries transient 429/503 responses with exponential backoff
starting at 2s (reported delays are honoured, each wait capped at 60s); validation
retries are unchanged.

Run the manual smoke scripts with real keys set (they never run in the automated suite):

```bash
uv run --project apps/api python scripts/smoke_llm.py
uv run --project apps/api python scripts/smoke_embeddings.py
uv run --project apps/api python scripts/smoke_search.py
uv run --project apps/api python scripts/validate_resources.py
```

## Tests and checks

```bash
make lint          # ruff check + format check
make typecheck     # mypy
make test          # unit + integration (Postgres/Redis from Compose)
make e2e           # end-to-end pipeline on fake providers
make api-types     # regenerate apps/web/src/lib/api-types.ts
make web-lint web-typecheck web-test web-format web-build
make verify        # all of the above, from a clean database
```

The test suite never calls the network or paid APIs. Integration and e2e tests create a
`gnosa_test` database and run migrations automatically.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) - pipeline, cache, retrieval targets, invariants
- [docs/BUILD_LOG.md](docs/BUILD_LOG.md) - phase-by-phase record
- [docs/DEVIATIONS.md](docs/DEVIATIONS.md) - differences from the scaffold
- [docs/STUBS.md](docs/STUBS.md) - every `NotImplementedError`
- [docs/FOLLOWUPS.md](docs/FOLLOWUPS.md) - out-of-scope ideas
- [docs/VERSIONS.md](docs/VERSIONS.md) - resolved versions
