# Followups

Useful ideas out of scope for this scaffold. Completed in Phase 9.

- Production Dockerfiles for the API, worker and web app.
- A real authentication provider to replace the `DEV_USER_EMAIL` stub.
- S3 (or other object storage) behind `StorageBackend`; the S3 class is a stub.
- A real cross-encoder or hosted reranker behind the `Reranker` protocol.
- Langfuse (or equivalent) tracing for LLM calls, tokens and latency.
- An evaluation harness for retrieval recall and citation precision.
- More companies in `resources.yaml` and more curated, verified resources. The file ships empty
  because no URL was opened and confirmed during the build; fill it and run
  `scripts/validate_resources.py`.
- Mock-question generation and answer feedback.
- Reddit API ingestion for interview reports.
- Recalibrate `RESUME_SIM_LOW`/`RESUME_SIM_HIGH`; the defaults are uncalibrated and depend on
  the embedding model.
- Print latency and usage consistently in the provider smoke scripts; today their output is
  minimal and the embedding/search SDK clients do not expose usage through the wrapper.
- Make provider rate-limit pacing configurable or proactive for low-quota accounts instead
  of learning the interval after the first 429.
