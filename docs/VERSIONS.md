# Versions

Resolved at build time (rule R1). Date: 2026-12-16.

## Toolchain

| Tool | Version | Notes |
| --- | --- | --- |
| OS | Windows 11 (MINGW64 / Git Bash) | R15 overridden by owner on 2026-12-16; native Windows used |
| Python | 3.13.15 | Owner instruction: use installed Python. Spec target 3.14 not used |
| uv | 0.11.2 | |
| Node.js | 24.13.0 | Spec target 26; installed LTS used (>= 24 gate passes) |
| pnpm | 12.18.0 | |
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

Resolved with `uv add` (latest stable at build time); exact versions recorded in `apps/api/uv.lock`.
See the lockfile for the authoritative resolved set.

## Web packages

Resolved with pnpm (latest stable at build time); exact versions recorded in `apps/web/pnpm-lock.yaml`.

## Database extensions

| Extension | Version |
| --- | --- |
| pgvector | 1.0.0 (>= 0.8.0; supports iterative_scan=relaxed_order) |
| PostgreSQL | 18 (image pgvector/pgvector:pg18) |
