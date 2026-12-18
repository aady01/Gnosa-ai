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
