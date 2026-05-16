from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from packages.core.entities import MetricSnapshotPayload, MetricSnapshotRead, PublishedPostCreate, PublishedPostRead
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage.repositories import MetricsRepository


class MetricsService:
    def __init__(self, session: Session, browser_bridge: BrowserBridgeClient) -> None:
        self.repository = MetricsRepository(session)
        self.browser_bridge = browser_bridge

    def create_published_post(self, payload: PublishedPostCreate) -> PublishedPostRead:
        post = self.repository.create_published_post(payload)
        return PublishedPostRead.model_validate(post)

    def list_snapshots(self, post_id: int) -> list[MetricSnapshotRead]:
        return [MetricSnapshotRead.model_validate(snapshot) for snapshot in self.repository.list_snapshots(post_id)]

    async def collect_post_metrics(self, post_id: int) -> MetricSnapshotRead | None:
        post = self.repository.get_published_post(post_id)
        if post is None:
            return None
        bridge_result = await self.browser_bridge.read_post_metrics(post.platform_code, post.post_url)
        payload = self._snapshot_payload(bridge_result)
        snapshot = self.repository.append_snapshot(post.id, payload)
        return MetricSnapshotRead.model_validate(snapshot)

    async def collect_due_post_metrics(self) -> list[MetricSnapshotRead]:
        snapshots: list[MetricSnapshotRead] = []
        for post in self.repository.list_active_posts():
            snapshot = await self.collect_post_metrics(post.id)
            if snapshot is not None:
                snapshots.append(snapshot)
        return snapshots

    def _snapshot_payload(self, bridge_result: dict[str, Any]) -> MetricSnapshotPayload:
        if isinstance(bridge_result.get("data"), dict):
            bridge_result = bridge_result["data"]
        content = bridge_result.get("content") if isinstance(bridge_result.get("content"), dict) else {}
        metrics = content.get("metrics") if isinstance(content.get("metrics"), dict) else {}
        if not metrics and isinstance(bridge_result.get("metrics"), dict):
            metrics = bridge_result["metrics"]
        return MetricSnapshotPayload(
            collected_at=datetime.utcnow(),
            views=metrics.get("views"),
            likes=metrics.get("likes"),
            comments=metrics.get("comments"),
            shares=metrics.get("shares"),
            favorites=metrics.get("favorites"),
            followers=metrics.get("followers"),
            raw_payload=bridge_result,
        )
