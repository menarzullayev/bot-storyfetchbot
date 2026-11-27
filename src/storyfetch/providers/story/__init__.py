"""Story provider package."""

from storyfetch.providers.story.v1 import StoryProviderV1, register_story_provider_v1

__all__ = ["StoryProviderV1", "register_story_provider_v1"]
