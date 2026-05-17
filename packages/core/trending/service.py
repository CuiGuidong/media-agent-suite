import asyncio
import logging
import random
from datetime import datetime

from sqlalchemy.orm import Session

from packages.core.entities import (
    TopicCreate,
    TopicRead,
    TrendingCategoryRead,
    TrendingCategoryUpdate,
    TrendingItemRead,
    TrendingItemList,
    TrendingKeywordCreate,
    TrendingKeywordRead,
)
from packages.core.trending.ai_processor import classify_and_score
from packages.integrations.browser_bridge.client import BrowserBridgeClient
from packages.storage.repositories import TopicRepository, TrendingRepository

logger = logging.getLogger(__name__)

PLATFORM_TRENDING_CONFIG: dict[str, dict] = {
    "x": {"method": "workflow", "workflow": "read_trending"},
    "weibo": {"method": "workflow", "workflow": "read_hot_search"},
    "zhihu": {"method": "search", "keyword": "热榜"},
    "bilibili": {"method": "search", "keyword": "热门排行榜"},
    "reddit": {"method": "search", "keyword": "popular today"},
    "xiaohongshu": {"method": "workflow", "workflow": "read_home"},
    "douyin": {"method": "search", "keyword": "热门"},
}

DEFAULT_CATEGORIES = [
    {"name": "科技", "keywords": ["AI", "芯片", "编程", "互联网", "数码"]},
    {"name": "娱乐", "keywords": ["明星", "综艺", "电影", "音乐", "八卦"]},
    {"name": "生活", "keywords": ["穿搭", "美食", "旅行", "家居", "健康"]},
    {"name": "知识", "keywords": ["教育", "学习", "科普", "读书", "心理"]},
    {"name": "财经", "keywords": ["股票", "基金", "经济", "理财"]},
    {"name": "社会", "keywords": ["热点事件", "民生", "政策", "法律"]},
    {"name": "体育", "keywords": ["足球", "篮球", "赛事", "健身"]},
    {"name": "其他", "keywords": []},
]

DEFAULT_KEYWORDS = ["AI", "自媒体", "短视频", "ChatGPT", "穿搭"]


class TrendingService:
    def __init__(
        self,
        session: Session,
        bridge_client: BrowserBridgeClient,
        llm_base_url: str,
        llm_api_key: str,
        llm_model: str,
    ) -> None:
        self.session = session
        self.bridge = bridge_client
        self.llm_base_url = llm_base_url
        self.llm_api_key = llm_api_key
        self.llm_model = llm_model
        self.repo = TrendingRepository(session)
        self.topic_repo = TopicRepository(session)

    def ensure_seeds(self) -> None:
        self.repo.seed_categories(DEFAULT_CATEGORIES)
        self.repo.seed_keywords(DEFAULT_KEYWORDS)
        self.session.commit()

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
    ) -> TrendingItemList:
        items, total = self.repo.list_items(
            mode=mode, category=category, platform=platform,
            page=page, size=size, sort=sort, order=order,
        )
        return TrendingItemList(
            items=[TrendingItemRead.model_validate(i) for i in items],
            total=total, page=page, size=size,
        )

    def get_item(self, item_id: int) -> TrendingItemRead | None:
        item = self.repo.get_item(item_id)
        if item is None:
            return None
        return TrendingItemRead.model_validate(item)

    def convert_to_topic(self, item_id: int) -> TopicRead | None:
        item = self.repo.get_item(item_id)
        if item is None:
            return None
        if item.topic_id:
            topic = self.topic_repo.get(item.topic_id)
            if topic:
                return TopicRead.model_validate(topic)
        topic = self.topic_repo.create(TopicCreate(
            title=item.title,
            source_type="trending",
            source_url=item.url,
            target_audience="自媒体受众",
            angle=item.ai_summary,
        ))
        self.repo.link_topic(item.id, topic.id)
        return TopicRead.model_validate(topic)

    def list_categories(self) -> list[TrendingCategoryRead]:
        cats = self.repo.list_categories()
        return [TrendingCategoryRead.model_validate(c) for c in cats]

    def update_category(self, cat_id: int, payload: TrendingCategoryUpdate) -> TrendingCategoryRead | None:
        cat = self.repo.get_category(cat_id)
        if cat is None:
            return None
        data = payload.model_dump(exclude_unset=True)
        cat = self.repo.update_category(cat, data)
        return TrendingCategoryRead.model_validate(cat)

    def list_keywords(self) -> list[TrendingKeywordRead]:
        kws = self.repo.list_keywords()
        return [TrendingKeywordRead.model_validate(k) for k in kws]

    def create_keyword(self, payload: TrendingKeywordCreate) -> TrendingKeywordRead:
        kw = self.repo.create_keyword(payload.keyword)
        return TrendingKeywordRead.model_validate(kw)

    def delete_keyword(self, keyword_id: int) -> bool:
        return self.repo.delete_keyword(keyword_id)

    def get_collection_status(self) -> dict:
        latest = self.repo.get_latest_collected_at()
        return {"last_collected_at": latest.isoformat() if latest else None}

    async def collect_all(self) -> int:
        """Run full collection: platform hot lists + keyword search."""
        self.ensure_seeds()
        total_collected = 0

        # Mode 1: Platform hot lists
        platforms = list(PLATFORM_TRENDING_CONFIG.items())
        random.shuffle(platforms)
        for platform, config in platforms:
            try:
                items = await self._fetch_platform(platform, config)
                count = self._store_items(items, platform, mode="global")
                total_collected += count
                self.session.commit()
                logger.info("Collected %d items from %s", count, platform)
            except Exception:
                self.session.rollback()
                logger.exception("Failed to collect from %s", platform)
            await asyncio.sleep(random.uniform(3, 8))

        # Mode 2: Keyword search
        keywords = self.repo.list_active_keywords()
        for kw in keywords:
            for platform in PLATFORM_TRENDING_CONFIG:
                try:
                    items = await self._search_keyword(platform, kw.keyword)
                    count = self._store_items(items, platform, mode="keyword", keyword=kw.keyword)
                    total_collected += count
                    self.session.commit()
                except Exception:
                    self.session.rollback()
                    logger.exception("Failed to search '%s' on %s", kw.keyword, platform)
                await asyncio.sleep(random.uniform(3, 8))

        # AI processing
        try:
            await self._process_unclassified()
            self.session.commit()
        except Exception:
            self.session.rollback()
            logger.exception("AI processing failed")

        # Auto-create topics
        try:
            self._auto_create_topics()
            self.session.commit()
        except Exception:
            self.session.rollback()
            logger.exception("Auto-create topics failed")

        # Cleanup old items
        try:
            self.repo.cleanup_old_items(days=7)
            self.session.commit()
        except Exception:
            self.session.rollback()
            logger.exception("Cleanup failed")
        return total_collected

    async def _fetch_platform(self, platform: str, config: dict) -> list[dict]:
        if config["method"] == "workflow":
            result = await self.bridge.run_workflow(
                site=platform, workflow=config["workflow"],
            )
        else:
            result = await self.bridge.search(platform, config["keyword"])
        return self._extract_items(result)

    async def _search_keyword(self, platform: str, keyword: str) -> list[dict]:
        result = await self.bridge.search(platform, keyword)
        return self._extract_items(result)

    def _extract_items(self, result: dict) -> list[dict]:
        # Browser-bridge response: {"ok":true, "data":{"content":{"items":[...]}}}
        data = result.get("data", result)
        if not isinstance(data, dict):
            return []

        # Try multiple locations for the items list
        items = data.get("items", [])
        if not isinstance(items, list) or not items:
            content = data.get("content", {})
            if isinstance(content, dict):
                items = content.get("items", [])
        if not isinstance(items, list):
            return []

        normalized = []
        for item in items:
            if not isinstance(item, dict):
                continue
            title = (
                item.get("title")
                or item.get("keyword")
                or item.get("topic")
                or item.get("text")
                or item.get("name")
                or ""
            )
            if not title:
                continue
            normalized.append({
                "title": title,
                "url": item.get("url") or item.get("link") or "",
                "snippet": (
                    item.get("snippet")
                    or item.get("description")
                    or item.get("text")
                    or item.get("label")
                    or ""
                ),
                "external_id": (
                    item.get("id")
                    or item.get("postId")
                    or item.get("noteId")
                    or item.get("rank")
                    or None
                ),
                "raw_data": item,
            })
        return normalized

    def _store_items(self, items: list[dict], platform: str, *, mode: str, keyword: str | None = None) -> int:
        count = 0
        now = datetime.utcnow()
        for item in items:
            if not item.get("title"):
                continue
            self.repo.upsert_item({
                "platform_code": platform,
                "external_id": item.get("external_id"),
                "title": item["title"],
                "url": item.get("url"),
                "snippet": item.get("snippet"),
                "raw_data": item.get("raw_data"),
                "mode": mode,
                "keyword": keyword,
                "collected_at": now,
            })
            count += 1
        return count

    async def _process_unclassified(self) -> None:
        """Run AI classification on items without ai_category."""
        from sqlalchemy import select

        from packages.storage.models import TrendingItem

        stmt = (
            select(TrendingItem)
            .where(TrendingItem.ai_category.is_(None))
            .order_by(TrendingItem.collected_at.desc())
            .limit(50)
        )
        items = list(self.session.scalars(stmt).all())
        if not items:
            return

        # Process in batches of 5
        for i in range(0, len(items), 5):
            batch = items[i : i + 5]
            item_dicts = [{"title": it.title, "snippet": it.snippet or ""} for it in batch]
            results = await classify_and_score(
                item_dicts, self.llm_base_url, self.llm_api_key, self.llm_model,
            )
            for item, result in zip(batch, results):
                self.repo.update_item_ai(
                    item.id,
                    category=result.get("category", "其他"),
                    score=float(result.get("score", 0)),
                    summary=result.get("summary", ""),
                )
            self.session.commit()

    def _auto_create_topics(self) -> None:
        """Auto-create topics for high-score items in configured categories."""
        cats = self.repo.list_categories()
        for cat in cats:
            if not cat.auto_create_topic:
                continue
            from sqlalchemy import select

            from packages.storage.models import TrendingItem

            stmt = (
                select(TrendingItem)
                .where(TrendingItem.ai_category == cat.name)
                .where(TrendingItem.ai_score >= cat.score_threshold)
                .where(TrendingItem.topic_id.is_(None))
                .order_by(TrendingItem.ai_score.desc())
                .limit(cat.top_n)
            )
            items = list(self.session.scalars(stmt).all())
            for item in items:
                topic = self.topic_repo.create(TopicCreate(
                    title=item.title,
                    source_type="trending",
                    source_url=item.url,
                    target_audience="自媒体受众",
                    angle=item.ai_summary,
                ))
                self.repo.link_topic(item.id, topic.id)
                logger.info("Auto-created topic '%s' from trending item %d", topic.title, item.id)
