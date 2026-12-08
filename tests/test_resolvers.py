"""Resolver engine tests — STORY-30..37."""

from __future__ import annotations

import pytest

from storyfetch.modules.target.application.contracts.resolver import ResolverContext, ResolverError
from storyfetch.modules.target.application.contracts.types import (
    ResolverInputType,
    UsernameLookupResult,
)
from storyfetch.modules.target.application.resolvers.contact import ContactResolver
from storyfetch.modules.target.application.resolvers.profile_link import ProfileLinkResolver
from storyfetch.modules.target.application.resolvers.story_link import StoryLinkResolver
from storyfetch.modules.target.application.resolvers.telegram_user_id import TelegramUserIdResolver
from storyfetch.modules.target.application.resolvers.user_share import UserShareResolver
from storyfetch.modules.target.application.resolvers.username import UsernameResolver
from storyfetch.modules.target.application.universal_resolver import UniversalResolverService
from storyfetch.modules.target.domain.target import TargetEntityType


async def _lookup(username: str) -> UsernameLookupResult:
    return UsernameLookupResult(
        telegram_user_id=123456789,
        username=username,
        title="Test User",
        entity_type=TargetEntityType.TELEGRAM_USER,
    )


@pytest.mark.asyncio
class TestResolvers:
    async def test_username_resolver(self) -> None:
        resolver = UsernameResolver()
        assert resolver.can_resolve("@testuser")
        ctx = ResolverContext(lookup_username=_lookup)
        result = await resolver.resolve("@testuser", ctx)
        assert result.telegram_user_id == 123456789
        assert result.username == "testuser"

    async def test_story_link_resolver(self) -> None:
        resolver = StoryLinkResolver()
        assert resolver.can_resolve("https://t.me/s/testuser/42")
        ctx = ResolverContext(lookup_username=_lookup)
        result = await resolver.resolve("https://t.me/s/testuser/42", ctx)
        assert result.telegram_user_id == 123456789

    async def test_profile_link_resolver(self) -> None:
        resolver = ProfileLinkResolver()
        assert resolver.can_resolve("t.me/testuser")
        ctx = ResolverContext(lookup_username=_lookup)
        result = await resolver.resolve("t.me/testuser", ctx)
        assert result.telegram_user_id == 123456789

    async def test_contact_resolver(self) -> None:
        resolver = ContactResolver()
        payload = '{"user_id": 999, "username": "bob", "first_name": "Bob"}'
        assert resolver.can_resolve(payload)
        result = await resolver.resolve(payload, ResolverContext())
        assert result.telegram_user_id == 999
        assert result.username == "bob"
        assert result.title == "Bob"

    async def test_user_share_resolver(self) -> None:
        resolver = UserShareResolver()
        payload = '{"type": "user_share", "user_id": 888, "username": "carol"}'
        assert resolver.can_resolve(payload)
        result = await resolver.resolve(payload, ResolverContext())
        assert result.telegram_user_id == 888

    async def test_telegram_user_id_resolver(self) -> None:
        resolver = TelegramUserIdResolver()
        assert resolver.can_resolve("tg://user?id=777")
        result = await resolver.resolve("777", ResolverContext())
        assert result.telegram_user_id == 777

    async def test_universal_resolver_detects_type(self) -> None:
        service = UniversalResolverService()
        assert service.detect_input_type("@alice") == ResolverInputType.USERNAME
        assert service.detect_input_type("999") == ResolverInputType.TELEGRAM_USER_ID
        assert service.detect_input_type('{"user_id": 1}') == ResolverInputType.CONTACT

    async def test_universal_resolver_without_lookup_raises(self) -> None:
        service = UniversalResolverService()
        with pytest.raises(ResolverError):
            await service.resolve("@nolookup")

    async def test_universal_resolver_with_constructor_lookup(self) -> None:
        service = UniversalResolverService(lookup_username=_lookup)
        result = await service.resolve("@alice")
        assert result.telegram_user_id == 123456789

    async def test_universal_resolver_end_to_end(self) -> None:
        service = UniversalResolverService()
        ctx = ResolverContext(lookup_username=_lookup)
        result = await service.resolve("t.me/testuser", ctx)
        assert result.telegram_user_id == 123456789
