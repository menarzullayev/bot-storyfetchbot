"""ORM ↔ domain mappers — used only inside repos/sqlalchemy/."""

from __future__ import annotations

from storyfetch.modules.account.domain.user import User
from storyfetch.modules.account.infrastructure.models.user import UserModel
from storyfetch.modules.billing.domain.entitlement import Entitlement
from storyfetch.modules.billing.domain.payment import Payment
from storyfetch.modules.billing.domain.subscription import Subscription
from storyfetch.modules.billing.infrastructure.models.entitlement import EntitlementModel
from storyfetch.modules.billing.infrastructure.models.payment import PaymentModel
from storyfetch.modules.billing.infrastructure.models.subscription import SubscriptionModel
from storyfetch.modules.channel_gate.domain.channel_gate import ChannelGate
from storyfetch.modules.channel_gate.infrastructure.models.channel_gate import ChannelGateModel
from storyfetch.modules.jobs.domain.job import Job
from storyfetch.modules.jobs.infrastructure.models.job import JobModel
from storyfetch.modules.notification.domain.notification import Notification
from storyfetch.modules.notification.infrastructure.models.notification import NotificationModel
from storyfetch.modules.session.domain.session import Session
from storyfetch.modules.session.infrastructure.models.session import SessionModel
from storyfetch.modules.story.domain.provider_registry import ProviderRegistry
from storyfetch.modules.story.infrastructure.models.provider_registry import ProviderRegistryModel
from storyfetch.modules.target.domain.target import Target
from storyfetch.modules.target.infrastructure.models.target import TargetModel
from storyfetch.modules.watch.domain.watch import Watch
from storyfetch.modules.watch.infrastructure.models.watch import WatchModel


def user_to_domain(row: UserModel) -> User:
    return User(
        id=row.id,
        telegram_user_id=row.telegram_user_id,
        username=row.username,
        first_name=row.first_name,
        last_name=row.last_name,
        language=row.language,
        status=row.status,
        created_at=row.created_at,
        updated_at=row.updated_at,
        language_code=row.language_code,
        is_premium=row.is_premium,
        is_bot=row.is_bot,
        added_to_attachment_menu=row.added_to_attachment_menu,
        last_start_payload=row.last_start_payload,
        first_start_payload=row.first_start_payload,
        last_seen_at=row.last_seen_at,
        first_download_at=row.first_download_at,
    )


def user_to_model(user: User) -> UserModel:
    return UserModel(
        telegram_user_id=user.telegram_user_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        language=user.language,
        status=user.status,
        language_code=user.language_code,
        is_premium=user.is_premium,
        is_bot=user.is_bot,
        added_to_attachment_menu=user.added_to_attachment_menu,
        last_start_payload=user.last_start_payload,
        first_start_payload=user.first_start_payload,
        last_seen_at=user.last_seen_at,
        first_download_at=user.first_download_at,
    )


def apply_user_to_model(user: User, row: UserModel) -> None:
    row.telegram_user_id = user.telegram_user_id
    row.username = user.username
    row.first_name = user.first_name
    row.last_name = user.last_name
    row.language = user.language
    row.status = user.status
    row.language_code = user.language_code
    row.is_premium = user.is_premium
    row.is_bot = user.is_bot
    row.added_to_attachment_menu = user.added_to_attachment_menu
    row.last_start_payload = user.last_start_payload
    row.first_start_payload = user.first_start_payload
    row.last_seen_at = user.last_seen_at
    row.first_download_at = user.first_download_at
    row.updated_at = user.updated_at


def session_to_domain(row: SessionModel) -> Session:
    return Session(
        id=row.id,
        owner_type=row.owner_type,
        owner_id=row.owner_id,
        encrypted_session=row.encrypted_session,
        risk_tier=row.risk_tier,
        capabilities=list(row.capabilities),
        status=row.status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def session_to_model(session: Session) -> SessionModel:
    return SessionModel(
        owner_type=session.owner_type,
        owner_id=session.owner_id,
        encrypted_session=session.encrypted_session,
        risk_tier=session.risk_tier,
        capabilities=list(session.capabilities),
        status=session.status,
    )


def apply_session_to_model(session: Session, row: SessionModel) -> None:
    row.owner_type = session.owner_type
    row.owner_id = session.owner_id
    row.encrypted_session = session.encrypted_session
    row.risk_tier = session.risk_tier
    row.capabilities = list(session.capabilities)
    row.status = session.status
    row.updated_at = session.updated_at


def target_to_domain(row: TargetModel) -> Target:
    return Target(
        id=row.id,
        entity_type=row.entity_type,
        telegram_user_id=row.telegram_user_id,
        username=row.username,
        title=row.title,
        last_story_id=row.last_story_id,
        last_story_date=row.last_story_date,
        last_check_at=row.last_check_at,
        status=row.status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def target_to_model(target: Target) -> TargetModel:
    return TargetModel(
        entity_type=target.entity_type,
        telegram_user_id=target.telegram_user_id,
        username=target.username,
        title=target.title,
        last_story_id=target.last_story_id,
        last_story_date=target.last_story_date,
        last_check_at=target.last_check_at,
        status=target.status,
    )


def apply_target_to_model(target: Target, row: TargetModel) -> None:
    row.entity_type = target.entity_type
    row.telegram_user_id = target.telegram_user_id
    row.username = target.username
    row.title = target.title
    row.last_story_id = target.last_story_id
    row.last_story_date = target.last_story_date
    row.last_check_at = target.last_check_at
    row.status = target.status
    row.updated_at = target.updated_at


def watch_to_domain(row: WatchModel) -> Watch:
    return Watch(
        id=row.id,
        user_id=row.user_id,
        target_id=row.target_id,
        last_notified_story_id=row.last_notified_story_id,
        status=row.status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def watch_to_model(watch: Watch) -> WatchModel:
    return WatchModel(
        user_id=watch.user_id,
        target_id=watch.target_id,
        last_notified_story_id=watch.last_notified_story_id,
        status=watch.status,
    )


def apply_watch_to_model(watch: Watch, row: WatchModel) -> None:
    row.user_id = watch.user_id
    row.target_id = watch.target_id
    row.last_notified_story_id = watch.last_notified_story_id
    row.status = watch.status
    row.updated_at = watch.updated_at


def job_to_domain(row: JobModel) -> Job:
    return Job(
        id=row.id,
        queue=row.queue,
        type=row.type,
        payload=dict(row.payload),
        status=row.status,
        attempts=row.attempts,
        max_attempts=row.max_attempts,
        scheduled_at=row.scheduled_at,
        started_at=row.started_at,
        finished_at=row.finished_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def job_to_model(job: Job) -> JobModel:
    return JobModel(
        queue=job.queue,
        type=job.type,
        payload=dict(job.payload),
        status=job.status,
        attempts=job.attempts,
        max_attempts=job.max_attempts,
        scheduled_at=job.scheduled_at,
        started_at=job.started_at,
        finished_at=job.finished_at,
    )


def apply_job_to_model(job: Job, row: JobModel) -> None:
    row.queue = job.queue
    row.type = job.type
    row.payload = dict(job.payload)
    row.status = job.status
    row.attempts = job.attempts
    row.max_attempts = job.max_attempts
    row.scheduled_at = job.scheduled_at
    row.started_at = job.started_at
    row.finished_at = job.finished_at
    row.updated_at = job.updated_at


def payment_to_domain(row: PaymentModel) -> Payment:
    return Payment(
        id=row.id,
        user_id=row.user_id,
        provider=row.provider,
        amount=row.amount,
        currency=row.currency,
        status=row.status,
        external_reference=row.external_reference,
        metadata=dict(row.metadata_json),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def payment_to_model(payment: Payment) -> PaymentModel:
    return PaymentModel(
        user_id=payment.user_id,
        provider=payment.provider,
        amount=payment.amount,
        currency=payment.currency,
        status=payment.status,
        external_reference=payment.external_reference,
        metadata_json=dict(payment.metadata),
    )


def apply_payment_to_model(payment: Payment, row: PaymentModel) -> None:
    row.user_id = payment.user_id
    row.provider = payment.provider
    row.amount = payment.amount
    row.currency = payment.currency
    row.status = payment.status
    row.external_reference = payment.external_reference
    row.metadata_json = dict(payment.metadata)
    row.updated_at = payment.updated_at


def subscription_to_domain(row: SubscriptionModel) -> Subscription:
    return Subscription(
        id=row.id,
        user_id=row.user_id,
        plan_code=row.plan_code,
        status=row.status,
        started_at=row.started_at,
        expires_at=row.expires_at,
        source_payment_id=row.source_payment_id,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def subscription_to_model(subscription: Subscription) -> SubscriptionModel:
    return SubscriptionModel(
        user_id=subscription.user_id,
        plan_code=subscription.plan_code,
        status=subscription.status,
        started_at=subscription.started_at,
        expires_at=subscription.expires_at,
        source_payment_id=subscription.source_payment_id,
    )


def apply_subscription_to_model(subscription: Subscription, row: SubscriptionModel) -> None:
    row.user_id = subscription.user_id
    row.plan_code = subscription.plan_code
    row.status = subscription.status
    row.started_at = subscription.started_at
    row.expires_at = subscription.expires_at
    row.source_payment_id = subscription.source_payment_id
    row.updated_at = subscription.updated_at


def entitlement_to_domain(row: EntitlementModel) -> Entitlement:
    return Entitlement(
        id=row.id,
        user_id=row.user_id,
        key=row.key,
        value=row.value,
        expires_at=row.expires_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def entitlement_to_model(entitlement: Entitlement) -> EntitlementModel:
    return EntitlementModel(
        user_id=entitlement.user_id,
        key=entitlement.key,
        value=entitlement.value,
        expires_at=entitlement.expires_at,
    )


def apply_entitlement_to_model(entitlement: Entitlement, row: EntitlementModel) -> None:
    row.user_id = entitlement.user_id
    row.key = entitlement.key
    row.value = entitlement.value
    row.expires_at = entitlement.expires_at
    row.updated_at = entitlement.updated_at


def notification_to_domain(row: NotificationModel) -> Notification:
    return Notification(
        id=row.id,
        user_id=row.user_id,
        type=row.type,
        payload=dict(row.payload_json),
        status=row.status,
        sent_at=row.sent_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def notification_to_model(notification: Notification) -> NotificationModel:
    return NotificationModel(
        user_id=notification.user_id,
        type=notification.type,
        payload_json=dict(notification.payload),
        status=notification.status,
        sent_at=notification.sent_at,
    )


def apply_notification_to_model(notification: Notification, row: NotificationModel) -> None:
    row.user_id = notification.user_id
    row.type = notification.type
    row.payload_json = dict(notification.payload)
    row.status = notification.status
    row.sent_at = notification.sent_at
    row.updated_at = notification.updated_at


def provider_registry_to_domain(row: ProviderRegistryModel) -> ProviderRegistry:
    return ProviderRegistry(
        id=row.id,
        provider_name=row.provider_name,
        provider_version=row.provider_version,
        enabled=row.enabled,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def provider_registry_to_model(entry: ProviderRegistry) -> ProviderRegistryModel:
    return ProviderRegistryModel(
        provider_name=entry.provider_name,
        provider_version=entry.provider_version,
        enabled=entry.enabled,
    )


def apply_provider_registry_to_model(entry: ProviderRegistry, row: ProviderRegistryModel) -> None:
    row.provider_name = entry.provider_name
    row.provider_version = entry.provider_version
    row.enabled = entry.enabled
    row.updated_at = entry.updated_at


def channel_gate_to_domain(row: ChannelGateModel) -> ChannelGate:
    return ChannelGate(
        id=row.id,
        chat_id=row.chat_id,
        chat_username=row.chat_username,
        invite_url=row.invite_url,
        title=row.title,
        enabled=row.enabled,
        sort_order=row.sort_order,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def channel_gate_to_model(gate: ChannelGate) -> ChannelGateModel:
    return ChannelGateModel(
        chat_id=gate.chat_id,
        chat_username=gate.chat_username.lstrip("@"),
        invite_url=gate.invite_url,
        title=gate.title,
        enabled=gate.enabled,
        sort_order=gate.sort_order,
    )


def apply_channel_gate_to_model(gate: ChannelGate, row: ChannelGateModel) -> None:
    row.chat_id = gate.chat_id
    row.chat_username = gate.chat_username.lstrip("@")
    row.invite_url = gate.invite_url
    row.title = gate.title
    row.enabled = gate.enabled
    row.sort_order = gate.sort_order
    row.updated_at = gate.updated_at
