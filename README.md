# Gnosa AI

Interview preparation maps grounded in recent interview reports.

Full setup and usage instructions are added in Phase 9.

## Smoke test (fake providers)

```bash
cd gnosa-ai
docker compose up -d --wait
cd apps/api && uv run alembic upgrade head && cd ../..
uv run --project apps/api python apps/api/tests/fixtures/make_fixtures.py --out data/
```

Start the API and worker in two terminals:

```bash
cd apps/api && uv run uvicorn app.main:app --port 8000
cd apps/api && uv run arq app.worker.settings.WorkerSettings
```

Then upload and analyze:

```bash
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
