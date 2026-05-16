import asyncio
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from apps.api.config import get_settings
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage import models
from packages.storage.database import get_session


PLATFORMS = {
    "bilibili": ("Bilibili", "https://www.bilibili.com"),
    "reddit": ("Reddit", "https://www.reddit.com"),
}

SEARCH_TARGETS = [
    ("bilibili", "AI 自媒体"),
    ("reddit", "AI content marketing"),
]


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def bridge_data(payload: dict[str, Any]) -> dict[str, Any]:
    data = payload.get("data")
    return data if isinstance(data, dict) else payload


def bridge_items(payload: dict[str, Any]) -> list[dict[str, Any]]:
    data = bridge_data(payload)
    items = data.get("items")
    if isinstance(items, list):
        return [item for item in items if isinstance(item, dict)]
    content = data.get("content")
    if isinstance(content, dict) and isinstance(content.get("items"), list):
        return [item for item in content["items"] if isinstance(item, dict)]
    return []


def content_payload(payload: dict[str, Any]) -> dict[str, Any]:
    data = bridge_data(payload)
    content = data.get("content")
    return content if isinstance(content, dict) else data


def upsert_platform(session: Session, code: str) -> models.Platform:
    platform = session.scalar(select(models.Platform).where(models.Platform.code == code))
    if platform is not None:
        return platform
    name, base_url = PLATFORMS[code]
    platform = models.Platform(code=code, name=name, base_url=base_url)
    session.add(platform)
    session.flush()
    return platform


def upsert_account(session: Session, platform: models.Platform) -> models.Account:
    account = session.scalar(
        select(models.Account).where(
            models.Account.platform_id == platform.id,
            models.Account.display_name == "browser-bridge public benchmark",
        )
    )
    if account is not None:
        return account
    account = models.Account(
        platform_id=platform.id,
        display_name="browser-bridge public benchmark",
        profile_url=platform.base_url,
        content_positioning="真实公开内容采集样例，用于驾驶舱非空基线。",
        allow_prepare_publish=False,
        allow_auto_publish=False,
    )
    session.add(account)
    session.flush()
    return account


def upsert_creator_watch(session: Session, platform_code: str, title: str, url: str) -> models.CreatorWatch:
    watch = session.scalar(select(models.CreatorWatch).where(models.CreatorWatch.profile_url == url))
    if watch is not None:
        return watch
    watch = models.CreatorWatch(
        platform_code=platform_code,
        nickname=title[:128],
        profile_url=url,
        reason="browser-bridge search real public result",
        tags=["benchmark", "real-data"],
        last_collected_at=utc_now(),
    )
    session.add(watch)
    session.flush()
    return watch


def is_profile_url(platform_code: str, url: str) -> bool:
    if platform_code == "bilibili":
        return "space.bilibili.com" in url
    if platform_code == "reddit":
        return "/r/" in url.rstrip("/")[-80:] or "/user/" in url
    return False


def is_post_url(platform_code: str, url: str) -> bool:
    if platform_code == "bilibili":
        return "bilibili.com/video/" in url
    if platform_code == "reddit":
        return "/comments/" in url
    return False


def first_watch(session: Session, platform_code: str) -> models.CreatorWatch | None:
    return session.scalar(select(models.CreatorWatch).where(models.CreatorWatch.platform_code == platform_code))


def upsert_topic_stack(
    session: Session,
    platform_code: str,
    account: models.Account,
    item: dict[str, Any],
    detail: dict[str, Any],
    approved: bool,
) -> models.PublishedPost | None:
    url = detail.get("url") or item.get("url")
    title = detail.get("title") or item.get("title")
    if not isinstance(url, str) or not isinstance(title, str) or not is_post_url(platform_code, url):
        return None

    topic = session.scalar(select(models.Topic).where(models.Topic.source_url == url))
    if topic is None:
        topic = models.Topic(
            title=title[:512],
            source_type="browser_bridge_search",
            source_url=url,
            target_audience="AI 自媒体运营者",
            angle=detail.get("description") or item.get("snippet"),
            platform_fit={platform_code: True},
            status="approved" if approved else "evaluating",
            notes="由 browser-bridge 真实公共结果写入。",
        )
        session.add(topic)
        session.flush()

    draft = session.scalar(select(models.ContentDraft).where(models.ContentDraft.topic_id == topic.id))
    if draft is None:
        draft = models.ContentDraft(
            topic_id=topic.id,
            outline=title,
            draft_text=detail.get("description") or item.get("snippet") or title,
            created_by="browser_bridge_seed",
        )
        session.add(draft)
        session.flush()

    variant = session.scalar(
        select(models.ContentVariant).where(
            models.ContentVariant.draft_id == draft.id,
            models.ContentVariant.platform_code == platform_code,
        )
    )
    if variant is None:
        variant = models.ContentVariant(
            draft_id=draft.id,
            platform_code=platform_code,
            title=title[:512],
            body=detail.get("description") or item.get("snippet") or title,
            tags=["AI", "自媒体", "real-data"],
            status="approved" if approved else "draft",
        )
        session.add(variant)
        session.flush()

    task = session.scalar(
        select(models.PublishTask).where(
            models.PublishTask.content_variant_id == variant.id,
            models.PublishTask.account_id == account.id,
        )
    )
    if task is None:
        task = models.PublishTask(
            content_variant_id=variant.id,
            account_id=account.id,
            platform_code=platform_code,
            status="waiting_human_confirm" if approved else "created",
            bridge_response={"sourceUrl": url, "seededFrom": "browser_bridge_search"},
        )
        session.add(task)
        session.flush()

    post = session.scalar(select(models.PublishedPost).where(models.PublishedPost.post_url == url))
    if post is None:
        post = models.PublishedPost(
            publish_task_id=task.id,
            platform_code=platform_code,
            account_id=account.id,
            post_url=url,
            external_post_id=detail.get("externalPostId"),
            published_at=utc_now(),
            title=title[:512],
        )
        session.add(post)
        session.flush()

    metrics = detail.get("metrics") if isinstance(detail.get("metrics"), dict) else {}
    session.add(
        models.MetricSnapshot(
            published_post_id=post.id,
            collected_at=utc_now(),
            views=metrics.get("views"),
            likes=metrics.get("likes"),
            comments=metrics.get("comments"),
            shares=metrics.get("shares"),
            favorites=metrics.get("favorites"),
            raw_payload={"searchItem": item, "detail": detail},
        )
    )
    watch = first_watch(session, platform_code)
    if watch is not None and session.scalar(select(models.CreatorPost).where(models.CreatorPost.post_url == url)) is None:
        session.add(
            models.CreatorPost(
                creator_watch_id=watch.id,
                platform_code=platform_code,
                post_url=url,
                title=title[:512],
                body_excerpt=detail.get("description") or item.get("snippet"),
                published_at=utc_now(),
                metrics=metrics,
                raw_payload=detail,
            )
        )
    return post


async def collect_and_seed() -> dict[str, int]:
    settings = get_settings()
    client = BrowserBridgeClient(settings.browser_bridge_base_url, settings.browser_bridge_timeout_seconds)
    session = get_session()
    counts = {"search_items": 0, "profile_watches": 0, "posts": 0}
    try:
        for platform_code, keyword in SEARCH_TARGETS:
            platform = upsert_platform(session, platform_code)
            account = upsert_account(session, platform)
            search_payload = await client.search(platform_code, keyword, timeout_seconds=30)
            items = bridge_items(search_payload)
            counts["search_items"] += len(items)

            for item in items[:8]:
                url = item.get("url")
                title = item.get("title")
                if isinstance(url, str) and isinstance(title, str) and is_profile_url(platform_code, url):
                    upsert_creator_watch(session, platform_code, title, url)
                    counts["profile_watches"] += 1

            seeded_posts = 0
            for item in items:
                url = item.get("url")
                if not isinstance(url, str) or not is_post_url(platform_code, url):
                    continue
                detail_payload = await client.read_post(platform_code, url, timeout_seconds=30)
                post = upsert_topic_stack(
                    session=session,
                    platform_code=platform_code,
                    account=account,
                    item=item,
                    detail=content_payload(detail_payload),
                    approved=seeded_posts < 2,
                )
                if post is not None:
                    seeded_posts += 1
                    counts["posts"] += 1
                if seeded_posts >= 3:
                    break
        session.commit()
        return counts
    finally:
        session.close()


if __name__ == "__main__":
    result = asyncio.run(collect_and_seed())
    print(result)
