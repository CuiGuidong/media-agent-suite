from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from packages.core.entities import (
    ContentDraftCreate,
    ContentDraftUpdate,
    ContentVariantCreate,
    ContentVariantStatus,
    CreatorWatchCreate,
    MetricSnapshotPayload,
    PublishedPostCreate,
    PublishTaskCreate,
    PublishTaskStatus,
    TopicCreate,
    TopicStatus,
    TopicUpdate,
)
from packages.storage import models


class TopicRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list(self) -> Sequence[models.Topic]:
        stmt = select(models.Topic).order_by(models.Topic.id.desc())
        return self.session.scalars(stmt).all()

    def get(self, topic_id: int) -> models.Topic | None:
        return self.session.get(models.Topic, topic_id)

    def create(self, payload: TopicCreate) -> models.Topic:
        topic = models.Topic(**payload.model_dump())
        self.session.add(topic)
        self.session.flush()
        self.session.refresh(topic)
        return topic

    def update(self, topic: models.Topic, payload: TopicUpdate) -> models.Topic:
        for key, value in payload.model_dump(exclude_unset=True).items():
            if isinstance(value, TopicStatus):
                value = value.value
            setattr(topic, key, value)
        self.session.flush()
        self.session.refresh(topic)
        return topic

    def update_status(self, topic: models.Topic, status: TopicStatus) -> models.Topic:
        topic.status = status.value
        self.session.flush()
        self.session.refresh(topic)
        return topic


class ContentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_draft(self, topic_id: int, payload: ContentDraftCreate) -> models.ContentDraft:
        draft = models.ContentDraft(topic_id=topic_id, **payload.model_dump())
        self.session.add(draft)
        self.session.flush()
        self.session.refresh(draft)
        return draft

    def get_draft(self, draft_id: int) -> models.ContentDraft | None:
        return self.session.get(models.ContentDraft, draft_id)

    def list_drafts(self, topic_id: int | None = None) -> Sequence[models.ContentDraft]:
        stmt = select(models.ContentDraft).order_by(models.ContentDraft.id.desc())
        if topic_id is not None:
            stmt = stmt.where(models.ContentDraft.topic_id == topic_id)
        return self.session.scalars(stmt).all()

    def update_draft(self, draft: models.ContentDraft, payload: ContentDraftUpdate) -> models.ContentDraft:
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(draft, key, value)
        self.session.flush()
        self.session.refresh(draft)
        return draft

    def create_variant(self, draft_id: int, payload: ContentVariantCreate) -> models.ContentVariant:
        data = payload.model_dump()
        data["platform_code"] = payload.platform_code.value
        data["status"] = payload.status.value
        variant = models.ContentVariant(draft_id=draft_id, **data)
        self.session.add(variant)
        self.session.flush()
        self.session.refresh(variant)
        return variant

    def list_variants(self, draft_id: int | None = None) -> Sequence[models.ContentVariant]:
        stmt = select(models.ContentVariant).order_by(models.ContentVariant.id.desc())
        if draft_id is not None:
            stmt = stmt.where(models.ContentVariant.draft_id == draft_id)
        return self.session.scalars(stmt).all()

    def get_variant(self, variant_id: int) -> models.ContentVariant | None:
        return self.session.get(models.ContentVariant, variant_id)

    def update_variant_status(
        self,
        variant: models.ContentVariant,
        status: ContentVariantStatus,
    ) -> models.ContentVariant:
        variant.status = status.value
        self.session.flush()
        self.session.refresh(variant)
        return variant


class PublishTaskRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def list(self) -> Sequence[models.PublishTask]:
        stmt = select(models.PublishTask).order_by(models.PublishTask.id.desc())
        return self.session.scalars(stmt).all()

    def get(self, task_id: int) -> models.PublishTask | None:
        return self.session.get(models.PublishTask, task_id)

    def create(self, payload: PublishTaskCreate, platform_code: str) -> models.PublishTask:
        task = models.PublishTask(
            content_variant_id=payload.content_variant_id,
            account_id=payload.account_id,
            platform_code=platform_code,
        )
        self.session.add(task)
        self.session.flush()
        self.session.refresh(task)
        return task

    def set_preparing(self, task: models.PublishTask, bridge_request: dict) -> models.PublishTask:
        task.status = PublishTaskStatus.PREPARING.value
        task.bridge_request = bridge_request
        task.error_message = None
        self.session.flush()
        self.session.refresh(task)
        return task

    def set_waiting_human_confirm(
        self,
        task: models.PublishTask,
        bridge_response: dict,
    ) -> models.PublishTask:
        task.status = PublishTaskStatus.WAITING_HUMAN_CONFIRM.value
        task.bridge_response = bridge_response
        self.session.flush()
        self.session.refresh(task)
        return task

    def set_failed(self, task: models.PublishTask, message: str) -> models.PublishTask:
        task.status = PublishTaskStatus.FAILED.value
        task.error_message = message
        self.session.flush()
        self.session.refresh(task)
        return task


class MetricsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_published_post(self, payload: PublishedPostCreate) -> models.PublishedPost:
        data = payload.model_dump()
        data["platform_code"] = payload.platform_code.value
        post = models.PublishedPost(**data)
        self.session.add(post)
        self.session.flush()
        self.session.refresh(post)
        return post

    def get_published_post(self, post_id: int) -> models.PublishedPost | None:
        return self.session.get(models.PublishedPost, post_id)

    def list_active_posts(self) -> Sequence[models.PublishedPost]:
        stmt = select(models.PublishedPost).where(models.PublishedPost.status == "active")
        return self.session.scalars(stmt).all()

    def list_snapshots(self, post_id: int) -> Sequence[models.MetricSnapshot]:
        stmt = (
            select(models.MetricSnapshot)
            .where(models.MetricSnapshot.published_post_id == post_id)
            .order_by(models.MetricSnapshot.collected_at.asc(), models.MetricSnapshot.id.asc())
        )
        return self.session.scalars(stmt).all()

    def append_snapshot(
        self,
        published_post_id: int,
        payload: MetricSnapshotPayload,
    ) -> models.MetricSnapshot:
        snapshot = models.MetricSnapshot(
            published_post_id=published_post_id,
            **payload.model_dump(),
        )
        self.session.add(snapshot)
        self.session.flush()
        self.session.refresh(snapshot)
        return snapshot


class CreatorRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_watch(self, payload: CreatorWatchCreate) -> models.CreatorWatch:
        data = payload.model_dump()
        data["platform_code"] = payload.platform_code.value
        watch = models.CreatorWatch(**data)
        self.session.add(watch)
        self.session.flush()
        self.session.refresh(watch)
        return watch

    def list_watches(self) -> Sequence[models.CreatorWatch]:
        stmt = select(models.CreatorWatch).order_by(models.CreatorWatch.id.desc())
        return self.session.scalars(stmt).all()

    def list_active_watches(self) -> Sequence[models.CreatorWatch]:
        stmt = select(models.CreatorWatch).where(models.CreatorWatch.status == "active")
        return self.session.scalars(stmt).all()

    def get_watch(self, watch_id: int) -> models.CreatorWatch | None:
        return self.session.get(models.CreatorWatch, watch_id)

    def mark_collected(self, watch: models.CreatorWatch) -> models.CreatorWatch:
        from datetime import datetime

        watch.last_collected_at = datetime.utcnow()
        self.session.flush()
        self.session.refresh(watch)
        return watch

    def add_post(self, watch: models.CreatorWatch, payload: dict) -> models.CreatorPost:
        post = models.CreatorPost(
            creator_watch_id=watch.id,
            platform_code=watch.platform_code,
            post_url=payload["post_url"],
            title=payload.get("title"),
            body_excerpt=payload.get("body_excerpt"),
            published_at=payload.get("published_at"),
            metrics=payload.get("metrics"),
            raw_payload=payload.get("raw_payload"),
        )
        self.session.add(post)
        self.session.flush()
        self.session.refresh(post)
        return post

    def list_posts(self, watch_id: int) -> Sequence[models.CreatorPost]:
        stmt = (
            select(models.CreatorPost)
            .where(models.CreatorPost.creator_watch_id == watch_id)
            .order_by(models.CreatorPost.id.desc())
        )
        return self.session.scalars(stmt).all()


class TrendingRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def upsert_item(self, data: dict) -> models.TrendingItem:
        """Insert or skip if (platform_code, external_id) already exists."""
        existing = None
        if data.get("external_id"):
            stmt = select(models.TrendingItem).where(
                models.TrendingItem.platform_code == data["platform_code"],
                models.TrendingItem.external_id == data["external_id"],
            )
            existing = self.session.scalars(stmt).first()
        if existing:
            return existing
        item = models.TrendingItem(**data)
        self.session.add(item)
        self.session.flush()
        self.session.refresh(item)
        return item

    def list_items(
        self,
        *,
        mode: str | None = None,
        category: str | None = None,
        platform: str | None = None,
        page: int = 1,
        size: int = 20,
        sort: str = "collected_at",
        order: str = "desc",
    ) -> tuple[Sequence[models.TrendingItem], int]:
        from sqlalchemy import func

        stmt = select(models.TrendingItem)
        if mode:
            stmt = stmt.where(models.TrendingItem.mode == mode)
        if category:
            stmt = stmt.where(models.TrendingItem.ai_category == category)
        if platform:
            stmt = stmt.where(models.TrendingItem.platform_code == platform)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self.session.scalar(count_stmt)

        sort_col = getattr(models.TrendingItem, sort, models.TrendingItem.collected_at)
        if order == "asc":
            stmt = stmt.order_by(sort_col.asc())
        else:
            stmt = stmt.order_by(sort_col.desc())
        stmt = stmt.offset((page - 1) * size).limit(size)
        items = self.session.scalars(stmt).all()
        return items, total or 0

    def get_item(self, item_id: int) -> models.TrendingItem | None:
        return self.session.get(models.TrendingItem, item_id)

    def update_item_ai(
        self, item_id: int, category: str, score: float, summary: str
    ) -> models.TrendingItem | None:
        item = self.session.get(models.TrendingItem, item_id)
        if item is None:
            return None
        item.ai_category = category
        item.ai_score = score
        item.ai_summary = summary
        self.session.flush()
        self.session.refresh(item)
        return item

    def link_topic(self, item_id: int, topic_id: int) -> models.TrendingItem | None:
        item = self.session.get(models.TrendingItem, item_id)
        if item is None:
            return None
        item.topic_id = topic_id
        self.session.flush()
        self.session.refresh(item)
        return item

    def list_categories(self) -> Sequence[models.TrendingCategory]:
        stmt = select(models.TrendingCategory).order_by(models.TrendingCategory.id)
        return self.session.scalars(stmt).all()

    def get_category(self, category_id: int) -> models.TrendingCategory | None:
        return self.session.get(models.TrendingCategory, category_id)

    def update_category(
        self, cat: models.TrendingCategory, data: dict
    ) -> models.TrendingCategory:
        for key, value in data.items():
            setattr(cat, key, value)
        self.session.flush()
        self.session.refresh(cat)
        return cat

    def seed_categories(self, defaults: list[dict]) -> None:
        existing = self.session.scalars(select(models.TrendingCategory)).first()
        if existing:
            return
        for cat in defaults:
            self.session.add(models.TrendingCategory(**cat))
        self.session.flush()

    def list_active_keywords(self) -> Sequence[models.TrendingKeyword]:
        stmt = select(models.TrendingKeyword).where(
            models.TrendingKeyword.is_active == True
        )
        return self.session.scalars(stmt).all()

    def list_keywords(self) -> Sequence[models.TrendingKeyword]:
        stmt = select(models.TrendingKeyword).order_by(models.TrendingKeyword.id)
        return self.session.scalars(stmt).all()

    def create_keyword(self, keyword: str) -> models.TrendingKeyword:
        kw = models.TrendingKeyword(keyword=keyword)
        self.session.add(kw)
        self.session.flush()
        self.session.refresh(kw)
        return kw

    def delete_keyword(self, keyword_id: int) -> bool:
        kw = self.session.get(models.TrendingKeyword, keyword_id)
        if kw is None:
            return False
        self.session.delete(kw)
        self.session.flush()
        return True

    def seed_keywords(self, defaults: list[str]) -> None:
        existing = self.session.scalars(select(models.TrendingKeyword)).first()
        if existing:
            return
        for kw in defaults:
            self.session.add(models.TrendingKeyword(keyword=kw))
        self.session.flush()

    def get_latest_collected_at(self):
        from datetime import datetime
        from sqlalchemy import func

        return self.session.scalar(
            select(func.max(models.TrendingItem.collected_at))
        )

    def cleanup_old_items(self, days: int = 7) -> int:
        from datetime import datetime, timedelta
        from sqlalchemy import delete

        cutoff = datetime.utcnow() - timedelta(days=days)
        stmt = delete(models.TrendingItem).where(
            models.TrendingItem.created_at < cutoff
        )
        result = self.session.execute(stmt)
        self.session.flush()
        return result.rowcount
