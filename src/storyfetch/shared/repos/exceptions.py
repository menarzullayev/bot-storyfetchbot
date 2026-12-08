"""Repository layer errors."""

from storyfetch.shared.exceptions import StoryFetchError


class RepositoryError(StoryFetchError):
    """Base error for persistence operations."""


class EntityNotFoundError(RepositoryError):
    """Raised when an entity id does not exist in the database."""


class InvalidEntityError(RepositoryError):
    """Raised when an entity is in an invalid state for the operation."""
