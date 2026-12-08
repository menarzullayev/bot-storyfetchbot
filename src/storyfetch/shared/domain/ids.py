"""Id helpers for entities read from the database."""


def require_id(value: int | None, what: str) -> int:
    """Return a persisted entity id; a missing id means the entity was never stored."""
    if value is None:
        msg = f"{what} has no id: it was not persisted"
        raise ValueError(msg)
    return value
