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
