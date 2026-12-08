"""Session validation helpers for Kurigram clients (STORY-27)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from pyrogram.errors import AuthKeyUnregistered, SessionRevoked, Unauthorized, UserDeactivated

from storyfetch.modules.account.domain.user import User, UserStatus
from storyfetch.modules.account.infrastructure.userbot.client import UserbotClient
from storyfetch.modules.account.infrastructure.userbot.exceptions import UserbotValidationError
from storyfetch.modules.session.domain.session import Session, SessionStatus


class ValidationFailureReason(StrEnum):
    NOT_CONNECTED = "not_connected"
    SESSION_DELETED = "session_deleted"
    SESSION_INVALID = "session_invalid"
    USER_BANNED = "user_banned"
    USER_DELETED = "user_deleted"
    NOT_AUTHORIZED = "not_authorized"
    SESSION_REVOKED = "session_revoked"
    TELEGRAM_ERROR = "telegram_error"


@dataclass(frozen=True, slots=True)
class ValidationResult:
    valid: bool
    reason: ValidationFailureReason | None = None
    telegram_user_id: int | None = None


def validate_domain_state(session: Session, user: User | None) -> ValidationResult | None:
    """Check DB-level session/user state before hitting Telegram."""
    if session.status == SessionStatus.DELETED:
        return ValidationResult(valid=False, reason=ValidationFailureReason.SESSION_DELETED)
    if session.status == SessionStatus.INVALID:
        return ValidationResult(valid=False, reason=ValidationFailureReason.SESSION_INVALID)
    if user is not None:
        if user.status == UserStatus.BANNED:
            return ValidationResult(valid=False, reason=ValidationFailureReason.USER_BANNED)
        if user.status == UserStatus.DELETED:
            return ValidationResult(valid=False, reason=ValidationFailureReason.USER_DELETED)
    return None


async def validate_telegram_client(client: UserbotClient) -> ValidationResult:
    """Verify the Kurigram client is authorized and active on Telegram."""
    if not client.is_connected:
        return ValidationResult(valid=False, reason=ValidationFailureReason.NOT_CONNECTED)
    try:
        me = await client.get_me()
    except (Unauthorized, AuthKeyUnregistered) as exc:
        raise UserbotValidationError(str(exc)) from exc
    except SessionRevoked:
        return ValidationResult(valid=False, reason=ValidationFailureReason.SESSION_REVOKED)
    except UserDeactivated:
        return ValidationResult(valid=False, reason=ValidationFailureReason.NOT_AUTHORIZED)
    except Exception:
        return ValidationResult(valid=False, reason=ValidationFailureReason.TELEGRAM_ERROR)

    if me is None:
        return ValidationResult(valid=False, reason=ValidationFailureReason.NOT_AUTHORIZED)
    return ValidationResult(valid=True, telegram_user_id=me.id)
