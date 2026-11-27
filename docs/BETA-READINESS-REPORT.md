# Beta Readiness Report

**Date:** 2026-06-16  
**Sprint:** P0 Runtime Orchestration  
**Test suite:** `uv run pytest -q` → **217 passed**

---

## P0 delivery summary

| Item | Status | Notes |
|------|--------|-------|
| P0-1 Worker runtime bootstrap | **Done** | `bootstrap()` calls `worker_runner.start_all()`; `shutdown_application()` stops workers |
| P0-2 Session restore bootstrap | **Done** | `restore_all_active()` runs after DB ready; per-session failure isolation |
| P0-3 Username lookup integration | **Done** | `UsernameLookupService` via Kurigram `get_chat`; wired in `UniversalResolverService` |
| P0-4 Watch session assignment | **Done** | `PollingService.enqueue_due_checks` uses `SessionSelectionService` (WATCH capability) |
| P0-5 User download flow | **Done** | Story handler enqueues `user_download` jobs; `MediaWorker` resolves, fetches, downloads, delivers |
| P0-6 Beta validation | **Done** | Full pytest green; docs updated |

---

## Scenario validation (10 areas)

| # | Area | Automated tests | Live Telegram |
|---|------|-----------------|---------------|
| 1 | Login flow | Handler + guard tests | Manual E2E required |
| 2 | Session encryption | `test_session_encryption` | N/A (synthetic blobs) |
| 3 | Session restore | `test_runtime_orchestration` bootstrap restore | Real session connect needs live API |
| 4 | Username resolver | `test_resolvers`, `test_runtime_orchestration` lookup wiring | `get_chat` against real users |
| 5 | Profile resolver | Resolver tests with stub lookup | Live lookup via wired service |
| 6 | Story resolver | Resolver pattern tests | Story link + fetch needs live API |
| 7 | Story download | `MediaWorker` user_download test (mocked pipeline) | Full download needs live stories |
| 8 | Temp storage | `test_storage_lifecycle` | Depends on real downloads |
| 9 | Notification delivery | `test_notification_engine` (6 tests) | Live bot delivery untested in CI |
| 10 | Watch engine | `test_watch_engine` + watch session assignment test | Live polling untested in CI |

---

## Closed-beta readiness

**Ready for closed beta with caveats:**

- Process starts workers, restores sessions, and exposes `@username` download UX.
- All orchestration paths have unit/integration coverage with stubs/mocks where Telegram is unavailable.
- Operators must provide valid userbot sessions and live Telegram credentials.

**Not yet validated without live Telegram:**

- Real login → restore → fetch → download → bot delivery chain
- Flood-wait / rate-limit behavior under load
- Session scheduler hook (P1)

---

## Recommended closed-beta checklist

1. Deploy with valid `MASTER_*` env vars and PostgreSQL (or SQLite for dev).
2. `/login` to create at least one ACTIVE session.
3. Restart process — confirm sessions restore (check logs: `session_restore_completed`).
4. Send `@username` — confirm story file delivered.
5. Register a watch — confirm watch_check jobs carry non-null `session_id`.
6. Monitor worker logs (`worker_started`, `worker_stopped`).

See [RUNTIME-METRICS-REPORT.md](./RUNTIME-METRICS-REPORT.md) for startup log fields.
