"""Canonical structured log event names (ADR-027)."""

from enum import StrEnum


class EventNames(StrEnum):
    APP_STARTED = "app_started"
    APP_STOPPED = "app_stopped"
    APP_READY = "app_ready"
    APP_STOPPING = "app_stopping"

    DB_CONNECT_STARTED = "db_connect_started"
    DB_CONNECT_SUCCESS = "db_connect_success"
    DB_CONNECT_FAILED = "db_connect_failed"
    DB_HEALTH_CHECK_PASSED = "db_health_check_passed"
    DB_HEALTH_CHECK_FAILED = "db_health_check_failed"
    DB_DISPOSED = "db_disposed"

    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    USER_LOGIN_STARTED = "user_login_started"
    USER_LOGIN_COMPLETED = "user_login_completed"
    USER_LOGIN_FAILED = "user_login_failed"
    USER_LOGOUT_STARTED = "user_logout_started"
    USER_LOGOUT_COMPLETED = "user_logout_completed"

    SESSION_RESTORE_STARTED = "session_restore_started"
    SESSION_RESTORE_COMPLETED = "session_restore_completed"
    SESSION_RESTORE_FAILED = "session_restore_failed"
    SESSION_VALIDATION_STARTED = "session_validation_started"
    SESSION_VALIDATION_COMPLETED = "session_validation_completed"
    SESSION_VALIDATION_FAILED = "session_validation_failed"

    BOT_STARTED = "bot_started"
    BOT_STOPPED = "bot_stopped"
    BOT_UPDATE_RECEIVED = "bot_update_received"

    JOB_CREATED = "job_created"
    JOB_STARTED = "job_started"
    JOB_FINISHED = "job_finished"
    JOB_FAILED = "job_failed"

    STORY_FETCH_STARTED = "story_fetch_started"
    STORY_FETCH_SUCCESS = "story_fetch_success"
    STORY_FETCH_FAILED = "story_fetch_failed"

    STORY_DOWNLOAD_STARTED = "story_download_started"
    HEARTBEAT_PING_FAILED = "heartbeat_ping_failed"
    HEALTH_SERVER_STARTED = "health_server_started"
    SENTRY_ENABLED = "sentry_enabled"
    USERNAME_LOOKUP_FAILED = "username_lookup_failed"
    STORY_DOWNLOAD_SUCCESS = "story_download_success"
    STORY_DOWNLOAD_FAILED = "story_download_failed"

    WATCH_CHECK_STARTED = "watch_check_started"
    WATCH_CHECK_FINISHED = "watch_check_finished"
    NEW_STORY_DETECTED = "new_story_detected"
    NOTIFICATION_SCHEDULED = "notification_scheduled"
    NOTIFICATION_DISPATCH_STARTED = "notification_dispatch_started"
    NOTIFICATION_DISPATCH_COMPLETED = "notification_dispatch_completed"
    NOTIFICATION_DISPATCH_FAILED = "notification_dispatch_failed"

    MEDIA_DELIVERY_STARTED = "media_delivery_started"
    MEDIA_DELIVERY_COMPLETED = "media_delivery_completed"
    MEDIA_DELIVERY_FAILED = "media_delivery_failed"

    WORKER_STARTED = "worker_started"
    WORKER_STOPPED = "worker_stopped"
    WORKER_TICK = "worker_tick"

    SESSION_SELECTED = "session_selected"
    SESSION_COOLDOWN_ENTERED = "session_cooldown_entered"

    STORAGE_CLEANUP_STARTED = "storage_cleanup_started"
    STORAGE_CLEANUP_COMPLETED = "storage_cleanup_completed"
    STORAGE_CLEANUP_FAILED = "storage_cleanup_failed"

    PAYMENT_CREATED = "payment_created"
    PAYMENT_APPROVED = "payment_approved"
    PAYMENT_FAILED = "payment_failed"

    CALLBACK_STALE_RECEIVED = "callback_stale_received"
