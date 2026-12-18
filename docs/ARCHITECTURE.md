# Architecture

## Components

- **API** (`apps/api/app/api`): FastAPI endpoints under `/v1`, SSE progress via Redis pubsub.
- **Worker** (`apps/api/app/worker`): ARQ task `run_analysis`, one job per analysis.
- **Pipeline** (`apps/api/app/pipeline`): six stages driven by `runner.run_pipeline`.
- **Data**: Postgres 18 with pgvector (shared interview evidence and per-user resumes) and Redis
  (queue, progress pubsub, research locks).
- **Web** (`apps/web`): Next.js 16 client; all logic is in the API.

## Pipeline

`run_pipeline` marks the analysis running, executes the stages in order, publishes progress
events, and marks it succeeded or failed with a safe error message.

| Stage | Progress | What it does |
| --- | --- | --- |
| `parse_inputs` | 0-15 | Redacts the resume, parses resume and JD with the extraction LLM, fetches a JD URL when needed, filters JD topic keys against the taxonomy, fills missing role family/level, replaces resume chunks with document embeddings. |
| `gap_analysis` | 15-30 | Synthesis LLM produces `GapAnalysis` from the redacted resume, parsed JD, and JD text. |
| `research` | 30-70 | Cache lookup, Redis lock, deterministic queries, search/fetch, per-page extraction, verbatim snippet filtering, embeddings, dedup clustering, `ON CONFLICT DO NOTHING` inserts, run stats and TTL. |
| `infer_topics` | 70-80 | Deterministic union of JD topics, role priors and evidence topics; hybrid search per candidate; scoring; keeps top nodes and strongly reported topics. |
| `build_map` | 80-92 | Synthesis LLM drafts rationale and study tips (payload after `PAYLOAD_JSON:`); numbers come from scoring; resources from YAML; evidence rows and practice questions. |
| `verify` | 92-100 | Enforces I1-I3, cleans gap analysis, recomputes summary counts/origin/untagged/unknown-date share and warnings. |

Failure handling: `UserFacingError` messages are shown to the user; other exceptions are logged
as `"<stage> failed: <ExceptionType>"` without leaking internals.

## Embedding calls per analysis

Embedding requests are batched at the stage boundaries (`EMBEDDING_BATCH_SIZE`, default
64 texts; Voyage `voyage-4` allows up to 1,000 texts and 320K tokens per request). Topic
vectors are computed once and reused by hybrid retrieval instead of re-embedding each
query. On the fake-provider end-to-end sample (4 resume chunks, 23 stored research
records, 36 candidate topics):

| Site | Before | After |
| --- | ---: | ---: |
| `parse_inputs` resume chunks | 1 | 1 (4 texts) |
| `research` new records | 23 (one per record) | 1 (23 texts) |
| `infer_topics` topic query vectors | 1 | 1 (36 texts) |
| `infer_topics` -> `hybrid_search` per topic | 36 (one per topic) | 0 (reuses precomputed vector) |
| **Total** | **61** | **3** |

Optional client-side limiters enforce `VOYAGE_RPM`/`VOYAGE_TPM` and `GEMINI_RPM` with
sliding one-minute windows when set; unset limits do nothing. Voyage token accounting
uses a conservative estimate of one token per 3 characters. On HTTP 429/503 Gemini retries
up to `GEMINI_MAX_RETRIES` (default 3) with exponential backoff starting at 2s, or an
API-reported delay, with each wait capped at 60s; schema-validation retries remain separate.

## Cache decision

Interview evidence is shared and expensive, so it is cached per
`(company_norm, role_family, level_band)`:

1. If `force_refresh` is false and a `research_runs` row with `status = succeeded` and
   `expires_at > now` exists, link it to the analysis and skip research.
2. Otherwise acquire the Redis lock `research:{company_norm}:{role_family}:{level_band}`
   (15-minute expiry). If it is held, wait for release and repeat the cache check.
3. A normal run expires after `RESEARCH_TTL_DAYS` (21). A run with zero stored records still
   succeeds but expires after 1 day (`stats.warning = "no_records"`) so the next request retries.
4. `force_refresh=true` (Re-research) bypasses the cache check.

## Two retrieval targets

1. **Interview evidence** - question-level `interview_records` from web sources. Retrieval is
   hybrid: a vector CTE and a keyword CTE (`tsv`/`websearch_to_tsquery`) over the same filters,
   fused with reciprocal rank fusion, then recency weighting. Metadata filters cover company,
   role families, level bands, round/record types, topic arrays and recency. Used to ground map
   nodes and practice questions.
2. **The candidate's resume** - `resume_chunks` per user, embedded as documents. Each topic
   query is embedded as a query and the maximum cosine over the chunks becomes `resume_strength`;
   this personalises priority and estimated hours. It is not shared between users.

## Invariants and where they are tested

- **I1 - every shown interview question traces to a record with a source URL.**
  `tests/integration/test_verify_stage.py::test_verify_invariants_and_summary` (dangling and
  source-less questions removed). Build-time resolution is in
  `apps/api/app/pipeline/stages/build_map.py`.
- **I2 - every node has origin/confidence/evidence_count; reported nodes keep evidence.**
  `tests/integration/test_verify_stage.py::test_verify_invariants_and_summary` (reported node
  without links is downgraded and `evidence_count` reset), plus
  `tests/e2e/test_pipeline_e2e.py::test_full_pipeline_fake_providers_and_cache` for reported
  nodes with evidence.
- **I3 - the LLM never generates URLs; resources are curated/search URLs validated before
  display.**
  `tests/integration/test_verify_stage.py::test_verify_invariants_and_summary` (link validation,
  `Resource` upsert, failing resources removed). Resource assembly is in
  `apps/api/app/pipeline/stages/build_map.py`.
- **I4 - resume text is PII; redact before LLM calls; support hard deletion.**
  `tests/e2e/test_pipeline_e2e.py::test_full_pipeline_fake_providers_and_cache` asserts no resume
  email or phone appears in any recorded LLM call;
  `tests/integration/test_api.py::test_upload_and_delete_resume` asserts the stored file and
  resume rows (with cascaded chunks/analyses/maps) are removed.
- **I5 - retrieval excludes evidence older than `RECENCY_MONTHS`; unknown dates are kept,
  flagged and down-weighted.**
  `tests/integration/test_hybrid_search.py::test_recency_cutoff_and_unknown_dates` and
  `tests/unit/test_retrieval_arithmetic.py` (recency/unknown-date weighting arithmetic).

## Storage and deletion

Resume files live behind `StorageBackend` (local by default). Deleting a resume removes the file
in the API handler; database cascades remove chunks, analyses, revision maps and nodes. Sources
and interview records are shared and are never deleted by user actions.

## Frontend flow

The form uploads the resume, creates the analysis and navigates to `/analyses/{id}`. The client
opens the SSE endpoint, falls back to polling on connection errors, renders progress, then loads
the map and resume feedback. Node checkboxes are optimistic TanStack mutations with rollback;
notes save 800 ms after typing. All external links pass through `isSafeUrl`.
