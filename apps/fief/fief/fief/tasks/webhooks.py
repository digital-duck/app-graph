import uuid

import dramatiq
from dramatiq.middleware import CurrentMessage

from fief import models
from fief.repositories import WebhookLogRepository, WebhookRepository
from fief.services.webhooks.delivery import WebhookDelivery, WebhookDeliveryError
from fief.services.webhooks.models import WebhookEvent
from fief.settings import settings
from fief.tasks.base import ObjectDoesNotExistTaskError, TaskBase


class DeliverWebhookTask(TaskBase):
    __name__ = "deliver_webhook"

    async def run(self, webhook_id: str, event: str) -> None:
        async with self.get_main_session() as session:
            webhook_repository = WebhookRepository(session)
            webhook: models.Webhook | None = await webhook_repository.get_by_id(
                uuid.UUID(webhook_id)
            )
            if webhook is None:
                raise ObjectDoesNotExistTaskError(models.Webhook, webhook_id)

            message = CurrentMessage.get_current_message()
            retries = message.options.get("retries", 0) if message is not None else 0

            webhook_delivery = WebhookDelivery(WebhookLogRepository(session))
            await webhook_delivery.deliver(
                webhook,
                WebhookEvent.model_validate_json(event),
                attempt=retries + 1,
            )


def should_retry_deliver_webhook(retries_so_far: int, exception: BaseException) -> bool:
    return retries_so_far < settings.webhooks_max_attempts and isinstance(
        exception, WebhookDeliveryError
    )


deliver_webhook = dramatiq.actor(
    DeliverWebhookTask(), retry_when=should_retry_deliver_webhook
)


class TriggerWebhooksTask(TaskBase):
    __name__ = "trigger_webhooks"

    async def run(self, event: str) -> None:
        event_type = WebhookEvent.model_validate_json(event).type
        async with self.get_main_session() as session:
            webhook_repository = WebhookRepository(session)
            webhooks: list[models.Webhook] = await webhook_repository.all()
            for webhook in webhooks:
                if event_type in webhook.events:
                    self.send_task(
                        deliver_webhook, webhook_id=str(webhook.id), event=event
                    )


trigger_webhooks = dramatiq.actor(TriggerWebhooksTask())