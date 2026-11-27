"""Cross-cutting domain exceptions."""


class StoryFetchError(Exception):
    """Base exception for StoryFetch."""


class SettingsValidationError(StoryFetchError):
    """Raised when configuration fails business validation."""

    def __init__(self, messages: list[str]) -> None:
        self.messages = messages
        super().__init__("\n".join(messages))
