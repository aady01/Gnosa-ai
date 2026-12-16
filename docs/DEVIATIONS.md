# Deviations

Differences between the scaffold document and what was actually built.

1. **Platform (R15 overridden).** The scaffold says stop on native Windows. The owner
   authorised building on Windows 11 with Git Bash on 2026-12-16. All commands are
   bash; Docker uses Linux containers. There is no WSL indirection.
2. **Python 3.13, not 3.14.** Owner instruction: use the installed Python (3.13.15).
3. **GNU make absent.** The Makefile is written to spec, but each target is run as its
   equivalent shell commands during verification. `make verify` is executed as the
   expanded command list.
4. **Redis image.** Kept `redis:7-alpine` (spec default). `redis:8-alpine` pulled
   successfully and is available; not switched to.
5. **Node 24, not 26.** Spec target is Node 26; installed LTS 24.13.0 used (>=24 gate
   passes). `.nvmrc` records 24.
6. **Postgres volume path.** The pgvector/pgvector:pg18 image expects its data volume at
   `/var/lib/postgresql` (PostgreSQL 18 layout), not `/var/lib/postgresql/data`. The
   Compose volume targets the former.
7. **pgvector extension version is 1.0.0**, newer than the 0.8.x assumed in the spec;
   `hnsw.iterative_scan = relaxed_order` is used.
8. **Makefile api-types path.** The target now writes `../web/openapi.json` while running
   in `apps/api`; the original relative path resolved inside the API directory.
9. **Next 16 cacheComponents.** The analysis route wraps the client view that calls
   `use(params)` in `<Suspense>` via a server page component; this is required for the
   prerender build with `cacheComponents: true`.
10. **TypeScript pinned to 5.9.3.** The final `pnpm update --latest` moved TypeScript to 7.0.2,
    but typescript-eslint (via eslint-config-next 16.5.1) refuses TS 7.0, so `pnpm lint` failed.
    TypeScript 5.9.3 is pinned until the ESLint stack supports TS 7.
