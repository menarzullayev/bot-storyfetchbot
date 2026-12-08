"""Sessions screen service + UI builder tests (Settings → Sessions)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from storyfetch.modules.account.domain.user import User, UserStatus
from storyfetch.modules.session.application.sessions_screen import SessionsScreenService
from storyfetch.modules.session.domain.session import (
    Session,
    SessionOwnerType,
    SessionRiskTier,
    SessionStatus,
)
from storyfetch.modules.session.domain.session_metrics import SessionMetrics
from storyfetch.presentation.bot.keyboards.common import (
    SESSION_ADD,
    SESSION_DELETE_PREFIX,
    SESSIONS_LIST,
    session_delete_callback,
    session_reconnect_callback,
    session_remove_callback,
    session_view_callback,
)
from storyfetch.presentation.bot.sessions_screen import (
    build_session_detail_markup,
    build_session_detail_text,
    build_session_remove_confirm_markup,
    build_session_remove_confirm_text,
    build_sessions_list_markup,
    build_sessions_list_text,
)
from storyfetch.runtime.container import Container
from storyfetch.shared.config.loader import load_settings
from storyfetch.shared.db.lifecycle import startup_database
from storyfetch.shared.db.uow import UnitOfWork
from storyfetch.shared.i18n.loader import I18n


@pytest.fixture
async def uow(alembic_db: str) -> UnitOfWork:
    await startup_database(alembic_db)
    settings = load_settings()
    container = Container.create(settings)
    container.mark_ready()
    return container.unit_of_work()


@pytest.fixture
def sessions_screen_service(alembic_db: str) -> SessionsScreenService:
    settings = load_settings()
    container = Container.create(settings)
    container.mark_ready()
    return container.services.sessions_screen


def _now() -> datetime:
    return datetime.now(UTC)


def _user(**overrides: object) -> User:
    now = _now()
    data: dict[str, object] = {
        "id": None,
        "telegram_user_id": 1808327630,
        "username": "menarzullayev",
        "first_name": "Test",
        "last_name": None,
        "language": "en",
        "status": UserStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return User(**data)  # type: ignore[arg-type]


def _session(*, owner_id: int, **overrides: object) -> Session:
    now = _now()
    data: dict[str, object] = {
        "id": None,
        "owner_type": SessionOwnerType.USER,
        "owner_id": owner_id,
        "encrypted_session": "enc:v1:fake",
        "risk_tier": SessionRiskTier.NORMAL,
        "capabilities": ["download", "watch"],
        "status": SessionStatus.ACTIVE,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return Session(**data)  # type: ignore[arg-type]


def _metrics(*, session_id: int, **overrides: object) -> SessionMetrics:
    now = _now()
    data: dict[str, object] = {
        "id": None,
        "session_id": session_id,
        "health_score": 80.0,
        "success_rate": 0.9,
        "error_count": 0,
        "flood_wait_until": None,
        "last_used_at": None,
        "cooldown_until": None,
        "created_at": now,
        "updated_at": now,
    }
    data.update(overrides)
    return SessionMetrics(**data)  # type: ignore[arg-type]


# --- Service: list_for_user ---------------------------------------------------


@pytest.mark.asyncio
async def test_list_for_user_returns_empty_when_no_sessions(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        await uow.users.add(_user())
        await uow.commit()

    items = await sessions_screen_service.list_for_user(telegram_user_id=1808327630)

    assert items == []


@pytest.mark.asyncio
async def test_list_for_user_excludes_deleted_sessions(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        user = await uow.users.add(_user())
        await uow.sessions.add(_session(owner_id=user.id, status=SessionStatus.ACTIVE))  # type: ignore[arg-type]
        await uow.sessions.add(_session(owner_id=user.id, status=SessionStatus.DELETED))  # type: ignore[arg-type]
        await uow.commit()

    items = await sessions_screen_service.list_for_user(telegram_user_id=1808327630)

    assert len(items) == 1
    assert items[0].status == SessionStatus.ACTIVE


@pytest.mark.asyncio
async def test_list_for_user_includes_health_score_when_metrics_exist(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        user = await uow.users.add(_user())
        with_metrics = await uow.sessions.add(_session(owner_id=user.id))  # type: ignore[arg-type]
        without_metrics = await uow.sessions.add(_session(owner_id=user.id))  # type: ignore[arg-type]
        await uow.session_metrics.add(
            _metrics(session_id=with_metrics.id, health_score=42.0)  # type: ignore[arg-type]
        )
        await uow.commit()

    items = await sessions_screen_service.list_for_user(telegram_user_id=1808327630)
    by_id = {item.session_id: item for item in items}

    assert by_id[with_metrics.id].health_score == 42.0  # type: ignore[index]
    assert by_id[without_metrics.id].health_score is None  # type: ignore[index]


# --- Service: get_detail --------------------------------------------------


@pytest.mark.asyncio
async def test_get_detail_returns_none_for_missing_session(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        await uow.users.add(_user())
        await uow.commit()

    detail = await sessions_screen_service.get_detail(telegram_user_id=1808327630, session_id=999)

    assert detail is None


@pytest.mark.asyncio
async def test_get_detail_returns_none_for_foreign_session(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        owner = await uow.users.add(_user())
        other = await uow.users.add(_user(telegram_user_id=999, username="other"))
        session = await uow.sessions.add(_session(owner_id=owner.id))  # type: ignore[arg-type]
        await uow.commit()

    detail = await sessions_screen_service.get_detail(
        telegram_user_id=other.telegram_user_id,
        session_id=session.id,  # type: ignore[arg-type]
    )

    assert detail is None


@pytest.mark.asyncio
async def test_get_detail_returns_full_fields_for_owned_session(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        user = await uow.users.add(_user())
        session = await uow.sessions.add(
            _session(owner_id=user.id, risk_tier=SessionRiskTier.TRUSTED)  # type: ignore[arg-type]
        )
        await uow.commit()

    detail = await sessions_screen_service.get_detail(
        telegram_user_id=1808327630,
        session_id=session.id,  # type: ignore[arg-type]
    )

    assert detail is not None
    assert detail.risk_tier == SessionRiskTier.TRUSTED
    assert detail.status == SessionStatus.ACTIVE
    assert detail.capabilities == ["download", "watch"]
    assert detail.health_score is None


# --- Service: remove --------------------------------------------------------


@pytest.mark.asyncio
async def test_remove_deletes_owned_session_and_returns_true(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        user = await uow.users.add(_user())
        session = await uow.sessions.add(_session(owner_id=user.id))  # type: ignore[arg-type]
        await uow.commit()

    removed = await sessions_screen_service.remove(
        telegram_user_id=1808327630,
        session_id=session.id,  # type: ignore[arg-type]
    )

    assert removed is True
    async with uow:
        reloaded = await uow.sessions.get_by_id(session.id)  # type: ignore[arg-type]
    assert reloaded is not None
    assert reloaded.status == SessionStatus.DELETED


@pytest.mark.asyncio
async def test_remove_returns_false_for_foreign_session(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        owner = await uow.users.add(_user())
        other = await uow.users.add(_user(telegram_user_id=999, username="other"))
        session = await uow.sessions.add(_session(owner_id=owner.id))  # type: ignore[arg-type]
        await uow.commit()

    removed = await sessions_screen_service.remove(
        telegram_user_id=other.telegram_user_id,
        session_id=session.id,  # type: ignore[arg-type]
    )

    assert removed is False
    async with uow:
        reloaded = await uow.sessions.get_by_id(session.id)  # type: ignore[arg-type]
    assert reloaded is not None
    assert reloaded.status == SessionStatus.ACTIVE


@pytest.mark.asyncio
async def test_remove_returns_false_for_missing_session(
    uow: UnitOfWork,
    sessions_screen_service: SessionsScreenService,
) -> None:
    async with uow:
        await uow.users.add(_user())
        await uow.commit()

    removed = await sessions_screen_service.remove(telegram_user_id=1808327630, session_id=999)

    assert removed is False


# --- Pure UI builders (no DB) ------------------------------------------------


def _item(**overrides: object) -> Any:
    from storyfetch.modules.session.application.sessions_screen import SessionListItem

    data: dict[str, object] = {
        "session_id": 1,
        "risk_tier": SessionRiskTier.NORMAL,
        "status": SessionStatus.ACTIVE,
        "created_at": _now(),
        "health_score": 80.0,
    }
    data.update(overrides)
    return SessionListItem(**data)  # type: ignore[arg-type]


def _detail(**overrides: object) -> Any:
    from storyfetch.modules.session.application.sessions_screen import SessionDetail

    data: dict[str, object] = {
        "session_id": 1,
        "risk_tier": SessionRiskTier.NORMAL,
        "status": SessionStatus.ACTIVE,
        "capabilities": ["download"],
        "created_at": _now(),
        "updated_at": _now(),
        "health_score": 80.0,
        "success_rate": 0.9,
        "last_used_at": None,
        "cooldown_until": None,
    }
    data.update(overrides)
    return SessionDetail(**data)  # type: ignore[arg-type]


def test_build_sessions_list_text_shows_empty_state() -> None:
    i18n = I18n(default_locale="en")
    text = build_sessions_list_text(i18n.t, [])
    assert "Private stories are supported too" in text
    assert "Close Friends" in text
    assert "Contacts-only" in text
    assert "Selected audience" in text


def test_build_sessions_list_markup_routes_to_view_callback_per_session() -> None:
    i18n = I18n(default_locale="en")
    items = [_item(session_id=1), _item(session_id=2, status=SessionStatus.INVALID)]

    kb = build_sessions_list_markup(i18n.t, items)

    assert kb.inline_keyboard[0][0].callback_data == session_view_callback(1)
    assert kb.inline_keyboard[1][0].callback_data == session_view_callback(2)
    assert kb.inline_keyboard[2][0].callback_data == SESSION_ADD


def test_build_session_detail_text_renders_risk_tier_and_status_without_raw_enum() -> None:
    i18n = I18n(default_locale="en")
    detail = _detail(risk_tier=SessionRiskTier.TRUSTED, status=SessionStatus.INVALID)

    text = build_session_detail_text(i18n.t, detail, "en")

    assert "Trusted" in text
    assert "Invalid" in text
    assert "SessionRiskTier" not in text
    assert "SessionStatus" not in text


def test_build_session_detail_markup_shows_reconnect_only_when_invalid() -> None:
    i18n = I18n(default_locale="en")

    active_kb = build_session_detail_markup(i18n.t, session_id=5, status=SessionStatus.ACTIVE)
    invalid_kb = build_session_detail_markup(i18n.t, session_id=5, status=SessionStatus.INVALID)

    active_callbacks = [btn.callback_data for row in active_kb.inline_keyboard for btn in row]
    invalid_callbacks = [btn.callback_data for row in invalid_kb.inline_keyboard for btn in row]

    assert session_reconnect_callback(5) not in active_callbacks
    assert session_reconnect_callback(5) in invalid_callbacks
    assert session_remove_callback(5) in active_callbacks
    assert SESSIONS_LIST in active_callbacks


def test_build_session_remove_confirm_markup_routes_delete_and_cancel() -> None:
    i18n = I18n(default_locale="en")

    kb = build_session_remove_confirm_markup(i18n.t, 9)

    callbacks = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert session_delete_callback(9) in callbacks
    assert any(cb.startswith(SESSION_DELETE_PREFIX) for cb in callbacks if cb)
    assert session_view_callback(9) in callbacks


def test_build_session_remove_confirm_text_includes_index() -> None:
    i18n = I18n(default_locale="en")
    text = build_session_remove_confirm_text(i18n.t, 9)
    assert "#9" in text
