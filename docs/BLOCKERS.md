# Blockers

## 2026-12-19 — Real Amazon analysis not completed (Gemini 503 capacity)

- **Goal:** complete one real Part 3 analysis for Amazon `SDE I Intern` using the sanitized
  resume attachment and the supplied JD with real Gemini, Voyage, and Firecrawl providers.
- **Impact:** no successful real analysis/map exists yet. Part 2 smokes and structured-output
  checks passed.
- **Attempts (cap: 3 real analyses):**
  1. `d4b86c6b-7915-4b3e-a0d6-ee55e9c945d5`: failed at `gap_analysis` with an empty Gemini
     response. Wrapper diagnostics and `max_output_tokens` (4096 → 16384) were fixed.
  2. `f3bb3af7-3cec-4ea9-9793-dea3b416616b`: passed `parse_inputs` and `gap_analysis`, then
     failed in `research` with Voyage free-tier `RateLimitError` (3 RPM / 10K TPM). Voyage
     wrapper pacing, caching, and one bounded retry were added.
  3. `538701a2-bff3-4881-9097-cf791c7735f2`: failed in `parse_inputs` after 7.38s with
     Gemini `503 UNAVAILABLE` (high demand), still failing after the wrapper's one 1s retry.
- **Reproduce:** start API + worker with real `.env`, create an analysis through
  `POST /v1/analyses` using the sanitized resume and Amazon JD, and poll
  `GET /v1/analyses/{id}`. Raw payloads/resume text are intentionally not stored in the repo.
- **Hypotheses:** transient Gemini capacity for `gemini-3.5-flash-lite` on the free tier;
  no evidence of a schema bug (all five real structured checks passed). Side effects from
  earlier attempts (stored sources/records) remain in dev Postgres and are shared/cached by
  design.
- **Next step:** allow one fresh attempt once Gemini 503 capacity clears (or with owner
  approval if the 3-attempt cap must be exceeded), and confirm a `succeeded` analysis with a
  `map_id`. Also verify Voyage pacing succeeds in full research on that run.

## Provider quota notes (non-blocking with current fixes)

- Gemini key: paid-only models (`gemini-4-carbon`, `gemini-4-neon`) return 429; configured
  free-tier models are `gemini-3.5-flash-lite` (extraction) and `gemini-helium` (synthesis).
  Gemini free-tier inputs/outputs may be used to improve Google products; the resume was
  sanitized before upload.
- Voyage free tier: 3 RPM and 10K TPM; wrapper retries one 429 and then paces requests at a
  minimum interval of 21s (bounded at 60s if an API header asks for longer) with per-text
  embedding cache.
- Firecrawl: search results may include `BLOCKED_DOMAINS`; worker wraps search in
  `GuardedSearchProvider` and the real smoke fetched only a safe first URL.
