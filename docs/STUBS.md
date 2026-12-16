# Stubs

Every `NotImplementedError` in the code, with its phase marker. Completed in Phase 9.

## Phase 3 (resolved in Phase 7)
- `app/core/deps.py::get_current_user` now upserts and returns the development user configured
  by `DEV_USER_EMAIL`; no external auth provider is wired.

## Phase 5
- `app/providers/storage/s3.py::S3Storage` (`put`/`get`/`delete`) ->
  `NotImplementedError("PHASE-9: S3 storage is configured but not implemented")`.

## Phase 6
- `app/retrieval/rerank.py::get_reranker` -> `NotImplementedError("PHASE-later: reranker")` for
  any `RERANKER` other than `none`.
