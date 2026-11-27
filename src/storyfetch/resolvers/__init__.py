"""Resolver engine — username, link, contact inputs (EPIC-4)."""

from storyfetch.resolvers.contact import ContactResolver
from storyfetch.resolvers.identity_mapper import map_identity, map_lookup_result
from storyfetch.resolvers.profile_link import ProfileLinkResolver
from storyfetch.resolvers.story_link import StoryLinkResolver
from storyfetch.resolvers.telegram_user_id import TelegramUserIdResolver
from storyfetch.resolvers.user_share import UserShareResolver
from storyfetch.resolvers.username import UsernameResolver

__all__ = [
    "ContactResolver",
    "ProfileLinkResolver",
    "StoryLinkResolver",
    "TelegramUserIdResolver",
    "UserShareResolver",
    "UsernameResolver",
    "map_identity",
    "map_lookup_result",
]
