import asyncio
import logging
import random
import re
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from packages.core.entities import (
    CreatorPostRead,
    CreatorProfileSnapshotRead,
    CreatorWatchCreate,
    CreatorWatchRead,
    PlatformCode,
    ResolveUrlResponse,
)
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage.repositories import CreatorRepository

logger = logging.getLogger(__name__)

# --- URL pattern matching ---

PLATFORM_URL_PATTERNS: dict[str, list[re.Pattern]] = {
    "xiaohongshu": [re.compile(r"xiaohongshu\.com")],
    "bilibili": [re.compile(r"bilibili\.com")],
    "douyin": [re.compile(r"douyin\.com")],
    "zhihu": [re.compile(r"zhihu\.com")],
    "weibo": [re.compile(r"weibo\.(com|cn)")],
    "x": [re.compile(r"(x\.com|twitter\.com)")],
    "reddit": [re.compile(r"reddit\.com")],
}

# Patterns that indicate a post URL (not profile). Checked against the path portion.
POST_URL_PATTERNS: dict[str, list[re.Pattern]] = {
    "xiaohongshu": [re.compile(r"/explore/|/discovery/item/"), re.compile(r"/search_result/\?keyword=")],
    "bilibili": [re.compile(r"/video/"), re.compile(r"/read/"), re.compile(r"/opus/")],
    "douyin": [re.compile(r"/video/"), re.compile(r"/note/")],
    "zhihu": [re.compile(r"/question/\d+/answer/"), re.compile(r"/p/\d+"), re.compile(r"/zvideo/")],
    "weibo": [re.compile(r"/\d+/\w{9,}")],
    "x": [re.compile(r"/status/\d+")],
    "reddit": [re.compile(r"/r/\w+/comments/")],
}


def detect_platform(url: str) -> str | None:
    for platform, patterns in PLATFORM_URL_PATTERNS.items():
        for pattern in patterns:
            if pattern.search(url):
                return platform
    return None


def detect_is_post_url(url: str, platform: str) -> bool:
    patterns = POST_URL_PATTERNS.get(platform, [])
    for pattern in patterns:
        if pattern.search(url):
            return True
    return False


class CreatorWatchService:
    def __init__(self, session: Session, browser_bridge: BrowserBridgeClient) -> None:
        self.session = session
        self.browser_bridge = browser_bridge
        self.repository = CreatorRepository(session)

    async def resolve_url(self, url: str) -> ResolveUrlResponse:
        """Resolve a URL (post or profile) to full profile information."""
        platform_code = detect_platform(url)
        if platform_code is None:
            raise ValueError(f"无法从 URL 识别平台: {url}")

        is_post = detect_is_post_url(url, platform_code)
        profile_url = url

        if is_post:
            profile_url = await self._resolve_post_to_profile(url, platform_code)
            if profile_url is None:
                raise ValueError(
                    "无法从作品链接解析出主页地址。请直接粘贴博主主页链接。"
                )

        profile_data = await self._fetch_profile_data(platform_code, profile_url)
        return ResolveUrlResponse(
            platform_code=PlatformCode(platform_code),
            profile_url=profile_url,
            nickname=profile_data.get("nickname"),
            avatar_url=profile_data.get("avatar_url"),
            bio=profile_data.get("bio"),
            followers=profile_data.get("followers"),
            following=profile_data.get("following"),
            total_likes=profile_data.get("total_likes"),
            posts_count=profile_data.get("posts_count"),
        )

    async def _resolve_post_to_profile(self, post_url: str, platform: str) -> str | None:
        """Call browser-bridge read_post to extract author profile URL."""
        try:
            result = await self.browser_bridge.read_post(platform, post_url)
            data = result.get("data", result)
            if isinstance(data, dict):
                content = data.get("content", data)
            else:
                content = {}
            if isinstance(content, dict):
                author = content.get("author", {})
                if isinstance(author, dict):
                    profile_url = author.get("profileUrl")
                    if profile_url:
                        return profile_url
        except Exception:
            logger.exception("Failed to resolve post URL to profile: %s", post_url)
        return None

    async def _fetch_profile_data(self, platform: str, profile_url: str) -> dict[str, Any]:
        """Fetch profile metrics from browser-bridge."""
        try:
            result = await self.browser_bridge.read_profile_metrics(platform, profile_url)
            data = result.get("data", result)
            if isinstance(data, dict):
                content = data.get("content", data)
            else:
                content = {}

            if not isinstance(content, dict):
                return {}

            metrics = content.get("metrics", {})
            if not isinstance(metrics, dict):
                metrics = {}

            return {
                "nickname": content.get("nickname"),
                "avatar_url": content.get("avatarUrl") or content.get("avatar_url"),
                "bio": content.get("bio") or content.get("description"),
                "followers": metrics.get("followers"),
                "following": metrics.get("following"),
                "total_likes": metrics.get("likes"),
                "posts_count": metrics.get("postsCount"),
                "recent_posts": content.get("recentPosts", []),
                "raw_content": content,
            }
        except Exception:
            logger.exception("Failed to fetch profile data for %s", profile_url)
            return {}

    async def create_watch_with_snapshot(self, payload: CreatorWatchCreate) -> CreatorWatchRead:
        """Create a watch and immediately populate with initial snapshot and posts."""
        watch = self.repository.create_watch(payload)
        platform = payload.platform_code.value

        # Fetch profile data for initial snapshot
        profile_data = await self._fetch_profile_data(platform, payload.profile_url)
        if profile_data:
            self.repository.create_profile_snapshot(
                watch.id,
                followers=profile_data.get("followers"),
                following=profile_data.get("following"),
                total_likes=profile_data.get("total_likes"),
                posts_count=profile_data.get("posts_count"),
                raw_payload=profile_data.get("raw_content"),
            )
            self.repository.sync_watch_metrics(
                watch,
                followers=profile_data.get("followers"),
                following=profile_data.get("following"),
                total_likes=profile_data.get("total_likes"),
                avatar_url=profile_data.get("avatar_url"),
                bio=profile_data.get("bio"),
            )
            # Pull recent posts
            recent_posts = profile_data.get("recent_posts", [])
            self._store_posts(watch, recent_posts)
            self.repository.mark_collected(watch)

        self.session.commit()
        return CreatorWatchRead.model_validate(watch)

    async def collect_watch(self, watch_id: int) -> list[CreatorPostRead]:
        """Collect latest data for a single creator: profile snapshot + post snapshots + new posts."""
        watch = self.repository.get_watch(watch_id)
        if watch is None:
            return []

        platform = watch.platform_code
        profile_data = await self._fetch_profile_data(platform, watch.profile_url)

        if not profile_data:
            self.repository.mark_collected(watch)
            self.session.commit()
            return []

        # Create profile snapshot
        self.repository.create_profile_snapshot(
            watch.id,
            followers=profile_data.get("followers"),
            following=profile_data.get("following"),
            total_likes=profile_data.get("total_likes"),
            posts_count=profile_data.get("posts_count"),
            raw_payload=profile_data.get("raw_content"),
        )

        # Sync denormalized fields
        self.repository.sync_watch_metrics(
            watch,
            followers=profile_data.get("followers"),
            following=profile_data.get("following"),
            total_likes=profile_data.get("total_likes"),
            avatar_url=profile_data.get("avatar_url"),
            bio=profile_data.get("bio"),
        )

        # Store new posts (dedup handles existing ones)
        recent_posts = profile_data.get("recent_posts", [])
        new_posts = self._store_posts(watch, recent_posts)

        # Create post snapshots for ALL recent posts (new and existing)
        self._snapshot_recent_posts(watch, recent_posts)

        self.repository.mark_collected(watch)
        self.session.commit()
        return [CreatorPostRead.model_validate(p) for p in new_posts]

    async def collect_active_watches(self) -> int:
        """Collect all active watches with error isolation and rate limiting."""
        collected = 0
        for watch in self.repository.list_active_watches_for_collection():
            try:
                await self.collect_watch(watch.id)
                collected += 1
            except Exception:
                logger.exception("Failed to collect creator %d (%s)", watch.id, watch.nickname)
                self.session.rollback()
            await asyncio.sleep(random.uniform(3, 8))
        return collected

    def list_watches(self) -> list[CreatorWatchRead]:
        return [CreatorWatchRead.model_validate(w) for w in self.repository.list_watches()]

    def get_watch(self, watch_id: int) -> CreatorWatchRead | None:
        watch = self.repository.get_watch(watch_id)
        if watch is None:
            return None
        return CreatorWatchRead.model_validate(watch)

    def update_watch(self, watch_id: int, payload) -> CreatorWatchRead | None:
        watch = self.repository.get_watch(watch_id)
        if watch is None:
            return None
        data = payload.model_dump(exclude_unset=True)
        watch = self.repository.update_watch(watch, data)
        return CreatorWatchRead.model_validate(watch)

    def delete_watch(self, watch_id: int) -> bool:
        return self.repository.delete_watch(watch_id)

    def list_posts(self, watch_id: int, *, page: int = 1, size: int = 20) -> tuple[list[CreatorPostRead], int]:
        posts, total = self.repository.list_posts(watch_id, page=page, size=size)
        return [CreatorPostRead.model_validate(p) for p in posts], total

    def list_profile_snapshots(self, watch_id: int) -> list[CreatorProfileSnapshotRead]:
        return [
            CreatorProfileSnapshotRead.model_validate(s)
            for s in self.repository.list_profile_snapshots(watch_id)
        ]

    def _store_posts(self, watch, recent_posts: list[dict]) -> list:
        """Store new posts with dedup. Returns list of newly created posts."""
        new_posts = []
        for item in recent_posts:
            if not isinstance(item, dict):
                continue
            post_url = item.get("url") or item.get("post_url")
            if not post_url:
                continue

            body_excerpt = item.get("bodyExcerpt") or item.get("body_excerpt") or ""
            body_full = item.get("body") or item.get("content") or item.get("bodyFull") or body_excerpt
            content_type = self._detect_content_type(item)

            post = self.repository.add_post(watch, {
                "post_url": post_url,
                "title": item.get("title"),
                "body_excerpt": body_excerpt,
                "body_full": body_full,
                "content_type": content_type,
                "published_at": self._parse_datetime(item.get("publishedAt") or item.get("published_at")),
                "metrics": item.get("metrics"),
                "raw_payload": item,
            })
            if post is not None:
                new_posts.append(post)
        return new_posts

    def _snapshot_recent_posts(self, watch, recent_posts: list[dict]) -> None:
        """Create snapshots for all recent posts (new and existing)."""
        for item in recent_posts:
            if not isinstance(item, dict):
                continue
            post_url = item.get("url") or item.get("post_url")
            if not post_url:
                continue

            existing_post = self.repository.find_post_by_url(watch.id, post_url)
            if existing_post is None:
                continue

            metrics = item.get("metrics", {})
            if not isinstance(metrics, dict):
                metrics = {}

            self.repository.create_post_snapshot(
                existing_post.id,
                views=metrics.get("views"),
                likes=metrics.get("likes"),
                comments=metrics.get("comments"),
                shares=metrics.get("shares"),
                favorites=metrics.get("favorites"),
                raw_payload=item,
            )

    def _detect_content_type(self, item: dict) -> str:
        media_type = item.get("mediaType") or item.get("media_type") or ""
        if media_type == "video":
            return "video"
        if media_type == "image":
            return "image"
        if media_type == "mixed":
            return "mixed"
        return "text"

    @staticmethod
    def _parse_datetime(value: Any) -> datetime | None:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                return None
        return None
