# Runtime Metrics Report

**Date:** 2026-06-16  
**Sprint:** P0 Runtime Orchestration

Structured log events emitted at application startup and shutdown.

---

## Startup sequence

```
app_started
  → db_connect_started / db_connect_success / db_health_check_passed
  → session_restore_started
  → session_restore_completed (per session) | session_restore_failed (per failure)
  → session_restore_completed (batch: success_count, failure_count)
  → worker_started (×6, one per queue)
  → app_ready (workers_started, sessions_restored, sessions_restore_failed)
```

## Shutdown sequence

```
app_stopping
  → worker_stopped (×6, reversed order)
  → db_disposed
  → app_stopped
```

---

## Worker inventory

| Queue | Worker class | Poll interval |
|-------|--------------|---------------|
| `media_free` | `MediaWorker` | 1.0s |
| `media_premium` | `MediaWorker` | 1.0s |
| `watch_check` | `WatchWorker` | 2.0s |
| `watch_notify` | `NotificationWorker` | 1.0s |
| `admin_tasks` | `AdminWorker` | 5.0s |
| `maintenance` | `StorageCleanupWorker` | 1.0s |

**Total workers started:** 6 (logged as `workers_started` on `app_ready`).

---

## Session restore metrics

| Field | Event | Description |
|-------|-------|-------------|
| `success_count` | `session_restore_completed` (batch) | Sessions connected and validated |
| `failure_count` | `session_restore_completed` (batch) | Sessions marked INVALID or skipped |
| `session_id` | `session_restore_completed` (per item) | Successful restore |
| `reason` | `session_restore_failed` | Failure cause (validation, decrypt, connect) |

Invalid sessions are persisted with `status=invalid` — failures are isolated per session.

---

## Session selection metrics

| Field | Event | Description |
|-------|-------|-------------|
| `session_id` | `session_selected` | Chosen session for capability |
| `capability` | `session_selected` | `profile`, `download`, or `watch` |
| `score` | `session_selected` | Multi-factor selection score |

Used by: username lookup (PROFILE), user download (DOWNLOAD), watch enqueue (WATCH).

---

## Test coverage (runtime orchestration)

| Test file | Coverage |
|-----------|----------|
| `test_bootstrap.py` | Lifecycle events, DB init |
| `test_runtime_orchestration.py` | Workers start/stop, restore, lookup wiring, watch session_id, user_download |
| `test_workers.py` | Six-queue runner, maintenance/admin handlers |
| `test_resolvers.py` | Constructor-injected `lookup_username` |

**Test count:** 217 passed.
