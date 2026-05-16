from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from packages.core.entities import CreatorPostRead, CreatorWatchCreate, CreatorWatchRead
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage.repositories import CreatorRepository


class CreatorWatchService:
    def __init__(self, session: Session, browser_bridge: BrowserBridgeClient) -> None:
        self.repository = CreatorRepository(session)
        self.browser_bridge = browser_bridge

    def create_watch(self, payload: CreatorWatchCreate) -> CreatorWatchRead:
        watch = self.repository.create_watch(payload)
        return CreatorWatchRead.model_validate(watch)

    def list_watches(self) -> list[CreatorWatchRead]:
        return [CreatorWatchRead.model_validate(watch) for watch in self.repository.list_watches()]

    def get_watch(self, watch_id: int) -> CreatorWatchRead | None:
        watch = self.repository.get_watch(watch_id)
        if watch is None:
            return None
        return CreatorWatchRead.model_validate(watch)

    def list_posts(self, watch_id: int) -> list[CreatorPostRead]:
        return [CreatorPostRead.model_validate(post) for post in self.repository.list_posts(watch_id)]

    async def collect_watch(self, watch_id: int) -> list[CreatorPostRead] | None:
        watch = self.repository.get_watch(watch_id)
        if watch is None:
            return None
        bridge_result = await self.browser_bridge.read_profile_metrics(watch.platform_code, watch.profile_url)
        posts = self._extract_recent_posts(bridge_result)
        created = [self.repository.add_post(watch, post) for post in posts]
        self.repository.mark_collected(watch)
        return [CreatorPostRead.model_validate(post) for post in created]

    async def collect_active_watches(self) -> int:
        collected = 0
        for watch in self.repository.list_active_watches():
            await self.collect_watch(watch.id)
            collected += 1
        return collected

    def _extract_recent_posts(self, bridge_result: dict[str, Any]) -> list[dict[str, Any]]:
        if isinstance(bridge_result.get("data"), dict):
            bridge_result = bridge_result["data"]
        content = bridge_result.get("content") if isinstance(bridge_result.get("content"), dict) else {}
        recent_posts = content.get("recentPosts") if isinstance(content.get("recentPosts"), list) else []
        posts: list[dict[str, Any]] = []
        for item in recent_posts:
            if not isinstance(item, dict):
                continue
            url = item.get("url") or item.get("post_url")
            if not url:
                continue
            posts.append(
                {
                    "post_url": url,
                    "title": item.get("title"),
                    "body_excerpt": item.get("bodyExcerpt") or item.get("body_excerpt"),
                    "published_at": self._parse_datetime(item.get("publishedAt") or item.get("published_at")),
                    "metrics": item.get("metrics"),
                    "raw_payload": item,
                }
            )
        return posts

    def _parse_datetime(self, value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                return None
        return None
