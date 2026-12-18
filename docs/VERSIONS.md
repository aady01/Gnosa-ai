# Versions

Resolved at build time (rule R1). Date: 2026-12-16.

## Toolchain

| Tool | Version | Notes |
| --- | --- | --- |
| OS | Windows 11 (MINGW64 / Git Bash) | R15 overridden by owner on 2026-12-16; native Windows used |
| Python | 3.13.15 | Owner instruction: use installed Python. Spec target 3.14 not used |
| uv | 0.11.2 | |
| Node.js | 24.13.0 | Spec target 26; installed LTS used (>= 24 gate passes) |
| pnpm | 12.18.0 installed; packageManager 12.29.0 | pnpm update --latest refreshed the packageManager field |
| git | 2.45.2.windows.1 | |
| Docker | 29.10.1 | Engine running, linux containers |
| Docker Compose | v5.8.1 | |
| GNU make | not installed | Makefile provided; equivalent commands run directly (see DEVIATIONS.md) |

## Images

| Image | Status |
| --- | --- |
| `pgvector/pgvector:pg18` | pulled OK |
| `redis:7-alpine` | pulled OK (used in Compose) |
| `redis:8-alpine` | pulled OK; kept 7-alpine per spec default |

## Python packages

Final `uv lock --upgrade` on 2026-12-16; exact versions recorded in `apps/api/uv.lock`.
Highlights: fastapi 0.168.1, pydantic 2.14.4, SQLAlchemy 2.1.10, alembic 1.20.1, arq 0.28.0,
pgvector 0.5.1, anthropic 2.21.0, google-genai 3.12.0 (optional `providers` extra),
httpx 0.29.0. See the lockfile for the authoritative set.

## Web packages

Final `pnpm update --latest` on 2026-12-16; exact versions recorded in `apps/web/pnpm-lock.yaml`.
Highlights: Next.js 16.5.1, React 19.3.1, TypeScript 5.9.3 (pinned; see DEVIATIONS.md),
ESLint 10.17.0, Tailwind CSS 4.3.5, Vitest 5.1.2, TanStack Query 5.108.7, zod 4.6.7.

## Database extensions

| Extension | Version |
| --- | --- |
| pgvector | 1.0.0 (>= 0.8.0; supports iterative_scan=relaxed_order) |
| PostgreSQL | 18 (image pgvector/pgvector:pg18) |

## Real provider models

Checked against official documentation on 2026-12-19. Model names only; keys live in the
gitignored `.env`.

| Setting | Value | Why / documentation |
| --- | --- | --- |
| `LLM_MODEL_EXTRACTION` | `gemini-3.5-flash-lite` | Stable, free-tier-available low-latency/cost model for high-volume extraction; supports structured outputs. Sources: https://ai.google.dev/gemini-api/docs/models and https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite |
| `LLM_MODEL_SYNTHESIS` | `gemini-helium` | Stable, free-tier-available model with best-in-class intelligence; supports structured outputs. The strongest models on the models page (`gemini-4-carbon`, `gemini-4-neon`) are not available on the Free tier. Sources: https://ai.google.dev/gemini-api/docs/models, https://ai.google.dev/gemini-api/docs/models/gemini-helium, https://ai.google.dev/gemini-api/docs/models/gemini-4-carbon, https://ai.google.dev/gemini-api/docs/models/gemini-4-neon |
| `EMBEDDING_MODEL` | `voyage-4` | Current general-purpose and multilingual retrieval embedding model; default output dimension 1024 (also supports 256, 512, 2048), 32,000-token context. Source: https://docs.voyageai.com/docs/embeddings |
| `EMBEDDING_DIM` | `1024` | Matches `voyage-4` default dimension and the existing vector schema/migration (unchanged in this task). Source: https://docs.voyageai.com/docs/embeddings |
| `SEARCH_PROVIDER` | `firecrawl` | Existing search provider wrapper; no model ID setting. |

Gemini API data-use terms checked at https://ai.google.dev/gemini-api/terms (effective
2026-03-23): on unpaid quota, Google uses submitted content and responses to provide,
improve, and develop products and machine learning technologies, and human reviewers may
read/annotate API input and output. The key does not have access to the paid-only Gemini 4
models (`gemini-4-carbon` returned HTTP 429 during a probe), so it is treated as the Free
tier for this run.
