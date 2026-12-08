"""SQLAlchemy declarative base — ORM models live under db/models/, not domain/."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Single metadata base for all ORM tables."""
