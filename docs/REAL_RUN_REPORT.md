# Real Run Report — 2026-12-19

Environment: Windows 11 / Git Bash, Python 3.13, Postgres 18 + pgvector and Redis from
Docker Compose. Providers: Gemini (`gemini-3.5-flash-lite` extraction, `gemini-helium`
synthesis), Voyage (`voyage-4`, 1024 dims), Firecrawl. No secrets or resume/JD text are
included here.

## Part 2 — real provider checks

| Check | Result | Model/profile | Latency | Usage / output | Notes |
| --- | --- | --- | --- | --- | --- |
| `scripts/smoke_llm.py` | pass | `gemini-helium` (synthesis) | not printed by script | input 234, output 27 tokens; `provider_ok=True` | Script completed normally. |
| `scripts/smoke_embeddings.py` | pass | `voyage-4`, dim 1024 | 6.233s command wall time | 2 vectors, lengths `[1024, 1024]` | Usage not exposed by the embedding smoke script. |
| `scripts/smoke_search.py` (1st) | fail | Firecrawl | 9.484s command wall time | returned 3 hits, then fetch wrapper error | `AttributeError: 'DocumentMetadata' object has no attribute 'get'` in `firecrawl.py`. Fixed to read both dict and SDK-model metadata. |
| `scripts/smoke_search.py` (retry) | pass | Firecrawl | 4.950s command wall time | 3 hits; fetched first safe URL, 19,596 chars | One result was a blocked domain; it was not fetched. Worker paths wrap search in `GuardedSearchProvider`. |
| `scripts/validate_resources.py` | pass | — | 1.623s command wall time | `resources.yaml is empty; nothing to check` | No URLs validated. |

### Structured-output checks (synthetic inputs only)

| Schema / role | Result | Model | Latency | Tokens (in/out) |
| --- | --- | --- | --- | --- |
| `ResumeParsed` / extraction | pass | `gemini-3.5-flash-lite` | 7,530 ms | 102 / 201 |
| `JDParsed` / extraction | pass | `gemini-3.5-flash-lite` | 6,194 ms | 86 / 140 |
| `GapAnalysis` / synthesis | pass | `gemini-helium` | 3,879 ms | 695 / 194 |
| `ExtractedRecords` / extraction | pass | `gemini-3.5-flash-lite` | 4,767 ms | 73 / 249 |
| `MapDraft` / synthesis | pass | `gemini-helium` | 3,479 ms | 464 / 150 |

All five parsed into their strict Pydantic schemas. `ResumeParsed` hit one transient
Gemini 503 and succeeded after the wrapper's single 1s retry.

### Real provider issues found and fixed

- `gemini-4-carbon` is paid-tier-only in current Gemini docs. A probe returned HTTP 429
  with a reported `retryDelay` of `41118s`; the wrapper originally honored that literally
  and slept for hours. It now caps retry delay at 60s and has a regression test. Free-tier
  available models were selected instead (`gemini-helium` and `gemini-3.5-flash-lite`).
- Firecrawl's installed SDK returns metadata as a Pydantic `DocumentMetadata` model rather
  than a dict. The wrapper now supports both shapes, with mocked tests.
- The first real pipeline gap call returned no Gemini text. The wrapper now logs safe empty-
  response diagnostics (finish reasons, thought/text part counts, token counts; never
  content) and raises its default `max_output_tokens` from 4096 to 16384. The next attempt
  passed gap analysis.
- Voyage's free tier allows 3 RPM / 10K TPM and the pipeline's research stage embeds one
  record per call. The wrapper now retries one 429 after a bounded backoff, then paces
  subsequent requests and caches per-text embeddings. The real pipeline still failed with
  Voyage `RateLimitError` before this fix; no post-fix Voyage pipeline run was completed
  because the final attempt failed earlier at Gemini.

Checks: 147 mocked tests passed with fake provider overrides; ruff check, ruff format check,
and mypy all passed.

## Part 3 — real Amazon analysis

Inputs:
- Resume: the exact attachment filename (`AdityaPratapSingh-salesforce.pdf`, two identical
  58,222-byte copies) was found. Before use, a working DOCX copy was created with the name
  line replaced and all contact/email/phone/profile/address/ID content removed. The
  sanitized copy re-parsed to 4,391 characters and passed PII pattern checks. The original
  was never printed or uploaded.
- JD: Amazon `SDE I Intern` job text (4,052 chars), company `Amazon`, role title `SDE I Intern`.
- Uploaded via `POST /v1/resumes`; analysis created via `POST /v1/analyses` against the
  local API with the ARQ worker using real providers (not fake).

Attempts (stopped at the 3-attempt cap):

1. `d4b86c6b-7915-4b3e-a0d6-ee55e9c945d5` — `parse_inputs` passed; `gap_analysis` failed
   with `gap_analysis failed: ValueError` (`Gemini response contained no text`). Fixed wrapper
   diagnostics and output budget as above.
2. `f3bb3af7-3cec-4ea9-9793-dea3b416616b` — `parse_inputs` and `gap_analysis` passed;
   `research` failed after ~137s with Voyage `RateLimitError` (free-tier 3 RPM / 10K TPM).
   Fixed Voyage pacing/caching as above.
3. `538701a2-bff3-4881-9097-cf791c7735f2` — failed in `parse_inputs` after 7.38s: Gemini
   `503 UNAVAILABLE` ("high demand"), persisted after the wrapper's one retry.

Outcome: **no successful real analysis or map was produced** (`status: failed`, `map_id: null`).
The third failure is a transient provider-capacity error, not a schema or pipeline-validation
failure. Further attempts wait on Gemini availability and are capped by the task's
3 real-analysis limit; see `docs/BLOCKERS.md`.

Database/dev data produced by these attempts remain in the local Postgres instance under
the IDs above; retry by creating a new analysis after Gemini availability recovers.
