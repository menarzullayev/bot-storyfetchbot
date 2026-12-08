"""Maintenance worker — cleanup and housekeeping (STORY-76)."""

from __future__ import annotations

from storyfetch.runtime.workers.storage_cleanup import StorageCleanupWorker

MaintenanceWorker = StorageCleanupWorker

__all__ = ["MaintenanceWorker", "StorageCleanupWorker"]
