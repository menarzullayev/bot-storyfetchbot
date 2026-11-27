# Production Blockers

Prioritized list of gaps preventing StoryFetchBot from running in production.  
Derived from E2E validation ([VALIDATION-REPORT.md](./VALIDATION-REPORT.md)) and P0 sprint ([BETA-READINESS-REPORT.md](./BETA-READINESS-REPORT.md)).

---

## P0 — Must fix before any production deploy

### ~~1. Workers never start~~ — resolved (P0-1)

`bootstrap()` now calls `worker_runner.start_all()` after session restore. Shutdown stops workers via `shutdown_services()`.

### ~~2. Username lookup not wired~~ — resolved (P0-3)

`UsernameLookupService` uses Kurigram `get_chat`; injected into `UniversalResolverService` via container.

### ~~3. Session restore not on startup~~ — resolved (P0-2)

`SessionRestoreService.restore_all_active()` called from `bootstrap()` after DB ready.

### ~~4. Watch polling broken for automation~~ — resolved (P0-4)

`PollingService.enqueue_due_checks` selects session via `SessionSelectionService` (WATCH capability).

---

## P1 — Required for core product value

### ~~5. No user-facing story download flow~~ — resolved (P0-5)

Story handler accepts `@username` / `t.me/...` → enqueues `user_download` → `MediaWorker` delivers via `MediaDeliveryService`.

### 6. Notification delivery — runtime only (EPIC-13 done)

Pipeline implemented (`NotificationDispatcher` → `MediaDeliveryService` → `TelegramNotifier`; ADR-058). Workers now start on boot. Still lacks live Telegram E2E validation.

**Fix:** Optional env-gated live delivery test.

### 7. Session scheduler orphaned

`SessionSchedulerService.process_expired_cooldowns` is not hooked into the maintenance loop.

**Fix:** Schedule cooldown reactivation in `MaintenanceWorker` or admin tick.

---

## P2 — Quality and confidence

### 8. No real Telegram E2E tests

Login, story fetch, and download are unvalidated against the live API.

**Fix:** Optional env-gated integration tests (credentials in CI secrets) for login → fetch → download.

### 9. ~~Storage lifecycle partial wiring~~ — resolved (EPIC-7)

`StorageCleanupWorker` + `LifecycleManager` wired in `WorkerRunner` (ADR-057). Workers now start on boot.

---

## Recently addressed (P0 sprint)

| Issue | Resolution |
|-------|------------|
| Workers never start | `bootstrap()` → `worker_runner.start_all()` |
| Session restore not on startup | `restore_all_active()` in `bootstrap()` |
| Username lookup not wired | `UsernameLookupService` + DI in container |
| Watch `session_id: None` | `SessionSelectionService` in `enqueue_due_checks` |
| No user download UX | `bot/handlers/story.py` + `MediaWorker.user_download` |
| Test suite | **217 passed** |

---

## Suggested implementation order (remaining)

1. Hook session scheduler into maintenance (P1-7).
2. Add env-gated live E2E tests (P2-8).
3. Run closed-beta checklist ([BETA-READINESS-REPORT.md](./BETA-READINESS-REPORT.md)).
4. Re-run full validation and update this document.
