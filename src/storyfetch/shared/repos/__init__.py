"""Repository errors shared by every feature (implementations: modules/<feature>/infrastructure)."""

from storyfetch.shared.repos.exceptions import (
    EntityNotFoundError,
    InvalidEntityError,
    RepositoryError,
)

__all__ = [
    "EntityNotFoundError",
    "InvalidEntityError",
    "RepositoryError",
]
