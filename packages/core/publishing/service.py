from sqlalchemy.orm import Session

from packages.core.entities import (
    ContentVariantPayload,
    PlatformCode,
    PublishPrepareResult,
    PublishTaskCreate,
    PublishTaskRead,
    PublishTaskStatus,
)
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage import models
from packages.storage.repositories import ContentRepository, PublishTaskRepository


class PublishingService:
    def __init__(self, session: Session, browser_bridge: BrowserBridgeClient) -> None:
        self.session = session
        self.browser_bridge = browser_bridge
        self.content = ContentRepository(session)
        self.tasks = PublishTaskRepository(session)

    def create_task(self, payload: PublishTaskCreate) -> PublishTaskRead:
        variant = self.content.get_variant(payload.content_variant_id)
        if variant is None:
            raise ValueError("content variant not found")
        account = self.session.get(models.Account, payload.account_id)
        if account is None:
            raise ValueError("account not found")
        if account.platform.code != variant.platform_code:
            raise ValueError("account platform does not match content variant platform")
        task = self.tasks.create(payload, platform_code=variant.platform_code)
        return PublishTaskRead.model_validate(task)

    def list_tasks(self) -> list[PublishTaskRead]:
        return [PublishTaskRead.model_validate(task) for task in self.tasks.list()]

    def get_task(self, task_id: int) -> PublishTaskRead | None:
        task = self.tasks.get(task_id)
        if task is None:
            return None
        return PublishTaskRead.model_validate(task)

    async def prepare_publish(
        self,
        task_id: int,
        platform_code: PlatformCode | None = None,
        payload: ContentVariantPayload | None = None,
    ) -> PublishPrepareResult:
        task = self.tasks.get(task_id)
        if task is None:
            raise ValueError("publish task not found")
        variant = self.content.get_variant(task.content_variant_id)
        if variant is None:
            raise ValueError("content variant not found")

        platform = platform_code or PlatformCode(variant.platform_code)
        params = payload.model_dump(mode="json") if payload is not None else self._variant_params(variant)
        bridge_request = {
            "site": platform.value,
            "workflow": "prepare_publish_post",
            "params": params,
        }
        self.tasks.set_preparing(task, bridge_request)
        try:
            bridge_result = await self.browser_bridge.prepare_publish(
                platform=platform.value,
                params=params,
            )
        except Exception as exc:
            self.tasks.set_failed(task, str(exc))
            self.session.commit()
            raise
        task = self.tasks.set_waiting_human_confirm(task, bridge_result)
        return PublishPrepareResult(
            task_id=task_id,
            status=PublishTaskStatus(task.status),
            platform_code=platform,
            bridge_result=bridge_result,
        )

    def _variant_params(self, variant) -> dict:
        return {
            "title": variant.title,
            "content": variant.body,
            "tags": variant.tags or [],
            "imagePaths": variant.image_suggestions or [],
        }
