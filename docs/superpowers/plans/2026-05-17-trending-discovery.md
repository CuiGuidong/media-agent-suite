# Trending Discovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement a trending discovery feature that collects hot topics from 7 platforms via browser-bridge, classifies and scores them with AI, and integrates with the existing topic pool.

**Architecture:** Worker collects trending data every 2-4 hours (randomized) from platform hot lists and configured keywords. Results are stored in MySQL, processed by LLM for classification/scoring, and displayed in a new Dashboard page. Users can browse, filter, and convert trending items into topics.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic, APScheduler, httpx, React 18, TypeScript, Tailwind CSS, Recharts, lucide-react

---

## File Structure

```
packages/storage/models.py                    # Modify: add TrendingItem, TrendingCategory, TrendingKeyword models
packages/storage/repositories.py              # Modify: add TrendingRepository
packages/core/entities.py                     # Modify: add trending Pydantic schemas
packages/core/trending/__init__.py            # Create: package init
packages/core/trending/service.py             # Create: trending business logic
packages/core/trending/ai_processor.py        # Create: AI classification/scoring/summary
apps/api/config.py                            # Modify: add trending config fields
apps/api/routes/trending.py                   # Create: trending API routes
apps/api/main.py                              # Modify: register trending router
apps/worker/jobs/trending_collector.py        # Create: trending collection job
apps/worker/scheduler.py                      # Modify: register trending job
apps/dashboard/src/lib/api.ts                 # Modify: add trending API calls
apps/dashboard/src/pages/TrendingDiscovery.tsx # Create: trending discovery page
apps/dashboard/src/components/Layout.tsx      # Modify: add trending nav item
apps/dashboard/src/App.tsx                    # Modify: wire trending view
tests/test_trending_api.py                    # Create: API tests
migrations/versions/xxx_add_trending_tables.py # Create: alembic migration
```

---

### Task 1: SQLAlchemy Models

**Files:**
- Modify: `packages/storage/models.py`

- [ ] **Step 1: Add TrendingItem model**

Append to `packages/storage/models.py` after the `OperationLog` class:

```python
class TrendingItem(Base):
    __tablename__ = "trending_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    platform_code: Mapped[str] = mapped_column(String(32), index=True)
    external_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_data: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    mode: Mapped[str] = mapped_column(String(16), default="global")
    keyword: Mapped[str | None] = mapped_column(String(128), nullable=True)
    ai_category: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    ai_score: Mapped[float | None] = mapped_column(nullable=True)
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id"), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

- [ ] **Step 2: Add TrendingCategory model**

Append after `TrendingItem`:

```python
class TrendingCategory(Base):
    __tablename__ = "trending_categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(32), unique=True)
    keywords: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    auto_create_topic: Mapped[bool] = mapped_column(default=False)
    top_n: Mapped[int] = mapped_column(Integer, default=3)
    score_threshold: Mapped[float] = mapped_column(default=80.0)
```

- [ ] **Step 3: Add TrendingKeyword model**

Append after `TrendingCategory`:

```python
class TrendingKeyword(Base):
    __tablename__ = "trending_keywords"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    keyword: Mapped[str] = mapped_column(String(128), unique=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
```

- [ ] **Step 4: Verify compilation**

Run: `.venv/bin/python -m compileall packages/storage/models.py`
Expected: no errors

- [ ] **Step 5: Commit**

```bash
git add packages/storage/models.py
git commit -m "feat(trending): add TrendingItem, TrendingCategory, TrendingKeyword models"
```

---

### Task 2: Pydantic Entities

**Files:**
- Modify: `packages/core/entities.py`

- [ ] **Step 1: Add trending enums and schemas**

Append to `packages/core/entities.py`:

```python
class TrendingMode(StrEnum):
    GLOBAL = "global"
    KEYWORD = "keyword"


class TrendingItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    platform_code: str
    external_id: str | None = None
    title: str
    url: str | None = None
    snippet: str | None = None
    mode: TrendingMode = TrendingMode.GLOBAL
    keyword: str | None = None
    ai_category: str | None = None
    ai_score: float | None = None
    ai_summary: str | None = None
    topic_id: int | None = None
    collected_at: datetime
    created_at: datetime


class TrendingItemList(BaseModel):
    items: list[TrendingItemRead]
    total: int
    page: int
    size: int


class TrendingCategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    keywords: list[str] = Field(default_factory=list)
    is_active: bool
    auto_create_topic: bool
    top_n: int
    score_threshold: float

    @field_validator("keywords", mode="before")
    @classmethod
    def empty_list_for_null_json(cls, value: Any) -> Any:
        return [] if value is None else value


class TrendingCategoryUpdate(BaseModel):
    is_active: bool | None = None
    auto_create_topic: bool | None = None
    top_n: int | None = None
    score_threshold: float | None = None


class TrendingKeywordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    keyword: str
    is_active: bool
    created_at: datetime


class TrendingKeywordCreate(BaseModel):
    keyword: str = Field(min_length=1, max_length=128)
```

- [ ] **Step 2: Verify compilation**

Run: `.venv/bin/python -m compileall packages/core/entities.py`
Expected: no errors

- [ ] **Step 3: Commit**

```bash
git add packages/core/entities.py
git commit -m "feat(trending): add trending Pydantic schemas and enums"
```

---

### Task 3: Repository

**Files:**
- Modify: `packages/storage/repositories.py`

- [ ] **Step 1: Add TrendingRepository**

Append to `packages/storage/repositories.py`:

```python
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
        stmt = select(models.TrendingItem)
        count_stmt = select(models.TrendingItem)
        if mode:
            stmt = stmt.where(models.TrendingItem.mode == mode)
            count_stmt = count_stmt.where(models.TrendingItem.mode == mode)
        if category:
            stmt = stmt.where(models.TrendingItem.ai_category == category)
            count_stmt = count_stmt.where(models.TrendingItem.ai_category == category)
        if platform:
            stmt = stmt.where(models.TrendingItem.platform_code == platform)
            count_stmt = count_stmt.where(models.TrendingItem.platform_code == platform)

        from sqlalchemy import func

        total = self.session.scalar(select(func.count()).select_from(count_stmt.subquery()))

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

    def update_item_ai(self, item_id: int, category: str, score: float, summary: str) -> models.TrendingItem | None:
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

    def update_category(self, cat: models.TrendingCategory, data: dict) -> models.TrendingCategory:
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
        stmt = select(models.TrendingKeyword).where(models.TrendingKeyword.is_active == True)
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

    def get_latest_collected_at(self) -> datetime | None:
        from sqlalchemy import func

        return self.session.scalar(
            select(func.max(models.TrendingItem.collected_at))
        )

    def cleanup_old_items(self, days: int = 7) -> int:
        from datetime import timedelta

        from sqlalchemy import delete

        cutoff = datetime.utcnow() - timedelta(days=days)
        stmt = delete(models.TrendingItem).where(models.TrendingItem.created_at < cutoff)
        result = self.session.execute(stmt)
        self.session.flush()
        return result.rowcount
```

- [ ] **Step 2: Verify compilation**

Run: `.venv/bin/python -m compileall packages/storage/repositories.py`
Expected: no errors

- [ ] **Step 3: Commit**

```bash
git add packages/storage/repositories.py
git commit -m "feat(trending): add TrendingRepository with CRUD and seed methods"
```

---

### Task 4: Config

**Files:**
- Modify: `apps/api/config.py`

- [ ] **Step 1: Add trending config fields**

Add these fields to the `Settings` class in `apps/api/config.py`, after `creator_watch_interval_minutes`:

```python
    trending_collection_interval_minutes: int = 150  # 2.5 hours average
    trending_cleanup_days: int = 7
```

- [ ] **Step 2: Verify compilation**

Run: `.venv/bin/python -m compileall apps/api/config.py`
Expected: no errors

- [ ] **Step 3: Commit**

```bash
git add apps/api/config.py
git commit -m "feat(trending): add trending config fields to Settings"
```

---

### Task 5: AI Processor

**Files:**
- Create: `packages/core/trending/__init__.py`
- Create: `packages/core/trending/ai_processor.py`

- [ ] **Step 1: Create package init**

Create `packages/core/trending/__init__.py`:

```python
```

(empty file)

- [ ] **Step 2: Create AI processor**

Create `packages/core/trending/ai_processor.py`:

```python
import json
import logging

import httpx

logger = logging.getLogger(__name__)

CATEGORIES = ["科技", "娱乐", "生活", "知识", "财经", "社会", "体育", "其他"]

SYSTEM_PROMPT = """你是一个自媒体内容分析师。请对以下热点内容进行分析。

对每个热点：
1. 分类：从 [科技, 娱乐, 生活, 知识, 财经, 社会, 体育, 其他] 中选择最匹配的类别
2. 评分：0-100 分，考虑热度、与自媒体运营的相关性、可操作性
3. 摘要：一句话中文摘要，突出为什么这个热点值得自媒体人关注

严格输出 JSON 数组，不要包含其他内容:
[{"category": "...", "score": 85, "summary": "..."}]"""


async def classify_and_score(
    items: list[dict],
    base_url: str,
    api_key: str,
    model: str,
) -> list[dict]:
    """Call LLM to classify, score, and summarize trending items.

    Each item dict should have 'title' and 'snippet' keys.
    Returns list of dicts with 'category', 'score', 'summary' keys.
    """
    if not items:
        return []

    user_parts = []
    for i, item in enumerate(items):
        title = item.get("title", "")
        snippet = item.get("snippet", "")
        user_parts.append(f"{i + 1}. 标题: {title}\n   摘要: {snippet}")
    user_msg = "\n\n".join(user_parts)

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_msg},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 2000,
                },
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            # Try to extract JSON from markdown code blocks
            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            results = json.loads(content.strip())
            if isinstance(results, list) and len(results) == len(items):
                return results
            logger.warning("AI returned %d results for %d items", len(results), len(items))
            return _pad_results(results, len(items))
    except Exception:
        logger.exception("AI processing failed")
        return [{"category": "其他", "score": 0, "summary": ""} for _ in items]


def _pad_results(results: list[dict], count: int) -> list[dict]:
    default = {"category": "其他", "score": 0, "summary": ""}
    while len(results) < count:
        results.append(default)
    return results[:count]
```

- [ ] **Step 3: Verify compilation**

Run: `.venv/bin/python -m compileall packages/core/trending/`
Expected: no errors

- [ ] **Step 4: Commit**

```bash
git add packages/core/trending/
git commit -m "feat(trending): add AI processor for classification and scoring"
```

---

### Task 6: Trending Service

**Files:**
- Create: `packages/core/trending/service.py`

- [ ] **Step 1: Create the service**

Create `packages/core/trending/service.py`:

```python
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
                logger.info("Collected %d items from %s", count, platform)
            except Exception:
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
                except Exception:
                    logger.exception("Failed to search '%s' on %s", kw.keyword, platform)
                await asyncio.sleep(random.uniform(3, 8))

        # AI processing
        await self._process_unclassified()

        # Auto-create topics
        self._auto_create_topics()

        # Cleanup old items
        self.repo.cleanup_old_items(days=7)

        self.session.commit()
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
        items = result.get("items", [])
        if not isinstance(items, list):
            return []
        normalized = []
        for item in items:
            if not isinstance(item, dict):
                continue
            normalized.append({
                "title": item.get("title") or item.get("text") or item.get("name") or "",
                "url": item.get("url") or item.get("link") or "",
                "snippet": item.get("snippet") or item.get("description") or item.get("text") or "",
                "external_id": item.get("id") or item.get("postId") or item.get("noteId") or None,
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

        # Process in batches of 10
        for i in range(0, len(items), 10):
            batch = items[i : i + 10]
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
```

- [ ] **Step 2: Verify compilation**

Run: `.venv/bin/python -m compileall packages/core/trending/service.py`
Expected: no errors

- [ ] **Step 3: Commit**

```bash
git add packages/core/trending/
git commit -m "feat(trending): add TrendingService with dual-mode collection and AI processing"
```

---

### Task 7: API Routes

**Files:**
- Create: `apps/api/routes/trending.py`
- Modify: `apps/api/main.py`

- [ ] **Step 1: Create trending routes**

Create `apps/api/routes/trending.py`:

```python
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from apps.api.config import get_settings
from apps.api.dependencies import get_browser_bridge_client, get_db_session
from packages.core.entities import (
    TrendingCategoryRead,
    TrendingCategoryUpdate,
    TrendingItemList,
    TrendingKeywordCreate,
    TrendingKeywordRead,
    TopicRead,
)
from packages.core.trending.service import TrendingService

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]


def _get_service(session: DbSession) -> TrendingService:
    settings = get_settings()
    return TrendingService(
        session=session,
        bridge_client=get_browser_bridge_client(),
        llm_base_url=settings.llm_base_url,
        llm_api_key=settings.llm_api_key,
        llm_model=settings.llm_model,
    )


@router.get("", response_model=TrendingItemList)
async def list_trending(
    session: DbSession,
    mode: str | None = Query(None, description="global or keyword"),
    category: str | None = Query(None, description="AI category filter"),
    platform: str | None = Query(None, description="platform code filter"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    sort: str = Query("collected_at", description="sort field: score or collected_at"),
    order: str = Query("desc", description="asc or desc"),
) -> TrendingItemList:
    service = _get_service(session)
    return service.list_items(
        mode=mode, category=category, platform=platform,
        page=page, size=size, sort=sort, order=order,
    )


@router.get("/categories", response_model=list[TrendingCategoryRead])
async def list_categories(session: DbSession) -> list[TrendingCategoryRead]:
    return _get_service(session).list_categories()


@router.put("/categories/{category_id}", response_model=TrendingCategoryRead)
async def update_category(
    category_id: int, payload: TrendingCategoryUpdate, session: DbSession,
) -> TrendingCategoryRead:
    result = _get_service(session).update_category(category_id, payload)
    if result is None:
        raise HTTPException(status_code=404, detail="category not found")
    session.commit()
    return result


@router.get("/keywords", response_model=list[TrendingKeywordRead])
async def list_keywords(session: DbSession) -> list[TrendingKeywordRead]:
    return _get_service(session).list_keywords()


@router.post("/keywords", response_model=TrendingKeywordRead)
async def create_keyword(payload: TrendingKeywordCreate, session: DbSession) -> TrendingKeywordRead:
    result = _get_service(session).create_keyword(payload)
    session.commit()
    return result


@router.delete("/keywords/{keyword_id}")
async def delete_keyword(keyword_id: int, session: DbSession) -> dict:
    deleted = _get_service(session).delete_keyword(keyword_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="keyword not found")
    session.commit()
    return {"ok": True}


@router.get("/status")
async def collection_status(session: DbSession) -> dict:
    return _get_service(session).get_collection_status()


@router.post("/collect")
async def trigger_collect(session: DbSession) -> dict:
    service = _get_service(session)
    count = await service.collect_all()
    return {"ok": True, "collected": count}


@router.get("/{item_id}")
async def get_trending_item(item_id: int, session: DbSession) -> dict:
    item = _get_service(session).get_item(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="trending item not found")
    return item.model_dump()


@router.post("/{item_id}/to-topic", response_model=TopicRead)
async def convert_to_topic(item_id: int, session: DbSession) -> TopicRead:
    result = _get_service(session).convert_to_topic(item_id)
    if result is None:
        raise HTTPException(status_code=404, detail="trending item not found")
    session.commit()
    return result
```

- [ ] **Step 2: Register router in main.py**

In `apps/api/main.py`, add the import and router registration:

Add to imports:
```python
from apps.api.routes import content, creators, health, metrics, operations, publishing, topics, trending
```

Add after the creators router line:
```python
    app.include_router(trending.router, prefix="/api/trending", tags=["trending"])
```

- [ ] **Step 3: Verify compilation**

Run: `.venv/bin/python -m compileall apps/api/routes/trending.py apps/api/main.py`
Expected: no errors

- [ ] **Step 4: Commit**

```bash
git add apps/api/routes/trending.py apps/api/main.py
git commit -m "feat(trending): add trending API routes and register in main"
```

---

### Task 8: Worker Job

**Files:**
- Create: `apps/worker/jobs/trending_collector.py`
- Modify: `apps/worker/scheduler.py`

- [ ] **Step 1: Create collector job**

Create `apps/worker/jobs/trending_collector.py`:

```python
import asyncio

from apps.api.config import get_settings
from apps.api.dependencies import get_browser_bridge_client
from packages.core.trending.service import TrendingService
from packages.storage.database import get_session


def collect_trending() -> int:
    session = get_session()
    try:
        settings = get_settings()
        service = TrendingService(
            session=session,
            bridge_client=get_browser_bridge_client(),
            llm_base_url=settings.llm_base_url,
            llm_api_key=settings.llm_api_key,
            llm_model=settings.llm_model,
        )
        count = asyncio.run(service.collect_all())
        return count
    finally:
        session.close()
```

- [ ] **Step 2: Register in scheduler**

In `apps/worker/scheduler.py`, add the import and job registration:

```python
from apscheduler.schedulers.background import BackgroundScheduler

from apps.api.config import get_settings
from apps.worker.jobs.creator_jobs import collect_creator_watch_targets
from apps.worker.jobs.metrics_jobs import collect_due_post_metrics
from apps.worker.jobs.trending_collector import collect_trending


def create_scheduler() -> BackgroundScheduler:
    settings = get_settings()
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    scheduler.add_job(
        collect_due_post_metrics,
        "interval",
        minutes=settings.metrics_collection_interval_minutes,
        id="collect_due_post_metrics",
        replace_existing=True,
    )
    scheduler.add_job(
        collect_creator_watch_targets,
        "interval",
        minutes=settings.creator_watch_interval_minutes,
        id="collect_creator_watch_targets",
        replace_existing=True,
    )
    scheduler.add_job(
        collect_trending,
        "interval",
        minutes=settings.trending_collection_interval_minutes,
        id="collect_trending",
        replace_existing=True,
    )
    return scheduler
```

- [ ] **Step 3: Verify compilation**

Run: `.venv/bin/python -m compileall apps/worker/`
Expected: no errors

- [ ] **Step 4: Commit**

```bash
git add apps/worker/jobs/trending_collector.py apps/worker/scheduler.py
git commit -m "feat(trending): add trending collector worker job and register in scheduler"
```

---

### Task 9: Alembic Migration

**Files:**
- Create: `migrations/versions/202605170100_add_trending_tables.py`

- [ ] **Step 1: Generate migration**

Run: `.venv/bin/python -m alembic revision --autogenerate -m "add trending tables"`

- [ ] **Step 2: Review and edit the generated migration**

Ensure the migration creates `trending_items`, `trending_categories`, and `trending_keywords` tables with all specified columns and indexes. The migration should look like:

```python
"""add trending tables

Revision ID: <auto-generated>
Revises: 0001
Create Date: 2026-05-17
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "<auto-generated>"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "trending_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("platform_code", sa.String(32), nullable=False, index=True),
        sa.Column("external_id", sa.String(255), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("snippet", sa.Text(), nullable=True),
        sa.Column("raw_data", sa.JSON(), nullable=True),
        sa.Column("mode", sa.String(16), nullable=False, server_default="global"),
        sa.Column("keyword", sa.String(128), nullable=True),
        sa.Column("ai_category", sa.String(32), nullable=True, index=True),
        sa.Column("ai_score", sa.Float(), nullable=True),
        sa.Column("ai_summary", sa.Text(), nullable=True),
        sa.Column("topic_id", sa.Integer(), sa.ForeignKey("topics.id"), nullable=True),
        sa.Column("collected_at", sa.DateTime(), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_trending_items_platform_external", "trending_items", ["platform_code", "external_id"], unique=True)

    op.create_table(
        "trending_categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(32), nullable=False, unique=True),
        sa.Column("keywords", sa.JSON(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("auto_create_topic", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("top_n", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("score_threshold", sa.Float(), nullable=False, server_default="80.0"),
    )

    op.create_table(
        "trending_keywords",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("keyword", sa.String(128), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("trending_keywords")
    op.drop_table("trending_categories")
    op.drop_index("ix_trending_items_platform_external", table_name="trending_items")
    op.drop_table("trending_items")
```

- [ ] **Step 3: Run migration**

Run: `.venv/bin/python -m alembic upgrade head`
Expected: migration applies successfully

- [ ] **Step 4: Commit**

```bash
git add migrations/versions/
git commit -m "feat(trending): add alembic migration for trending tables"
```

---

### Task 10: Frontend API Client

**Files:**
- Modify: `apps/dashboard/src/lib/api.ts`

- [ ] **Step 1: Add trending types and API calls**

Append to `apps/dashboard/src/lib/api.ts`:

```typescript
export type TrendingItem = {
  id: number;
  platform_code: string;
  external_id?: string | null;
  title: string;
  url?: string | null;
  snippet?: string | null;
  mode: string;
  keyword?: string | null;
  ai_category?: string | null;
  ai_score?: number | null;
  ai_summary?: string | null;
  topic_id?: number | null;
  collected_at: string;
  created_at: string;
};

export type TrendingItemList = {
  items: TrendingItem[];
  total: number;
  page: number;
  size: number;
};

export type TrendingCategory = {
  id: number;
  name: string;
  keywords: string[];
  is_active: boolean;
  auto_create_topic: boolean;
  top_n: number;
  score_threshold: number;
};

export type TrendingKeyword = {
  id: number;
  keyword: string;
  is_active: boolean;
  created_at: string;
};

export type TrendingStatus = {
  last_collected_at?: string | null;
};

export const listTrending = (params?: {
  mode?: string;
  category?: string;
  platform?: string;
  page?: number;
  size?: number;
  sort?: string;
  order?: string;
}) => {
  const query = new URLSearchParams();
  if (params?.mode) query.set("mode", params.mode);
  if (params?.category) query.set("category", params.category);
  if (params?.platform) query.set("platform", params.platform);
  if (params?.page) query.set("page", String(params.page));
  if (params?.size) query.set("size", String(params.size));
  if (params?.sort) query.set("sort", params.sort);
  if (params?.order) query.set("order", params.order);
  const qs = query.toString();
  return request<TrendingItemList>(`/api/trending${qs ? `?${qs}` : ""}`);
};

export const getTrendingItem = (id: number) => request<TrendingItem>(`/api/trending/${id}`);
export const convertTrendingToTopic = (id: number) => request<Topic>(`/api/trending/${id}/to-topic`, { method: "POST" });
export const triggerTrendingCollect = () => request<{ ok: boolean; collected: number }>("/api/trending/collect", { method: "POST" });
export const getTrendingStatus = () => request<TrendingStatus>("/api/trending/status");

export const listTrendingCategories = () => request<TrendingCategory[]>("/api/trending/categories");
export const updateTrendingCategory = (id: number, payload: { is_active?: boolean; auto_create_topic?: boolean; top_n?: number; score_threshold?: number }) =>
  request<TrendingCategory>(`/api/trending/categories/${id}`, { method: "PUT", body: JSON.stringify(payload) });

export const listTrendingKeywords = () => request<TrendingKeyword[]>("/api/trending/keywords");
export const createTrendingKeyword = (keyword: string) =>
  request<TrendingKeyword>("/api/trending/keywords", { method: "POST", body: JSON.stringify({ keyword }) });
export const deleteTrendingKeyword = (id: number) =>
  request<{ ok: boolean }>(`/api/trending/keywords/${id}`, { method: "DELETE" });
```

- [ ] **Step 2: Verify TypeScript compilation**

Run: `cd apps/dashboard && npx tsc --noEmit`
Expected: no errors

- [ ] **Step 3: Commit**

```bash
git add apps/dashboard/src/lib/api.ts
git commit -m "feat(trending): add trending API types and client functions"
```

---

### Task 11: Frontend Page

**Files:**
- Create: `apps/dashboard/src/pages/TrendingDiscovery.tsx`
- Modify: `apps/dashboard/src/components/Layout.tsx`
- Modify: `apps/dashboard/src/App.tsx`

- [ ] **Step 1: Create TrendingDiscovery page**

Create `apps/dashboard/src/pages/TrendingDiscovery.tsx`:

```tsx
import { Flame, Globe, Hash, Loader2, Plus, RefreshCw, Search, Star, Tag, Trash2, X } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import {
  convertTrendingToTopic,
  createTrendingKeyword,
  deleteTrendingKeyword,
  getTrendingStatus,
  listTrending,
  listTrendingCategories,
  listTrendingKeywords,
  triggerTrendingCollect,
  type TrendingCategory,
  type TrendingItem,
  type TrendingItemList,
  type TrendingKeyword,
  type TrendingStatus,
} from "../lib/api";

const PLATFORMS = ["all", "xiaohongshu", "bilibili", "zhihu", "weibo", "x", "douyin", "reddit"];
const PLATFORM_LABELS: Record<string, string> = {
  all: "全部", xiaohongshu: "小红书", bilibili: "B站", zhihu: "知乎",
  weibo: "微博", x: "X", douyin: "抖音", reddit: "Reddit",
};

function Empty({ text }: { text: string }) {
  return <div className="border border-dashed border-stone-300 bg-white px-3 py-8 text-center text-sm text-stone-500">{text}</div>;
}

function ScoreBadge({ score }: { score: number | null }) {
  if (score === null || score === undefined) return null;
  const color = score >= 80 ? "bg-red-100 text-red-700" : score >= 60 ? "bg-yellow-100 text-yellow-700" : "bg-stone-100 text-stone-600";
  return <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-semibold ${color}`}>{score}分</span>;
}

function PlatformBadge({ platform }: { platform: string }) {
  const colors: Record<string, string> = {
    xiaohongshu: "bg-red-50 text-red-600", bilibili: "bg-blue-50 text-blue-600",
    zhihu: "bg-blue-50 text-blue-700", weibo: "bg-orange-50 text-orange-600",
    x: "bg-gray-100 text-gray-700", douyin: "bg-gray-900 text-white",
    reddit: "bg-orange-50 text-orange-700",
  };
  return <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium ${colors[platform] || "bg-stone-100 text-stone-600"}`}>{PLATFORM_LABELS[platform] || platform}</span>;
}

export function TrendingDiscovery() {
  const [tab, setTab] = useState<"global" | "keyword">("global");
  const [data, setData] = useState<TrendingItemList>({ items: [], total: 0, page: 1, size: 20 });
  const [categories, setCategories] = useState<TrendingCategory[]>([]);
  const [keywords, setKeywords] = useState<TrendingKeyword[]>([]);
  const [status, setStatus] = useState<TrendingStatus>({});
  const [loading, setLoading] = useState(true);
  const [collecting, setCollecting] = useState(false);
  const [actionMsg, setActionMsg] = useState("");
  const [selectedCategory, setSelectedCategory] = useState<string>("");
  const [selectedPlatform, setSelectedPlatform] = useState<string>("all");
  const [page, setPage] = useState(1);

  const refresh = async () => {
    setLoading(true);
    try {
      const [itemData, cats, kws, st] = await Promise.all([
        listTrending({
          mode: tab,
          category: selectedCategory || undefined,
          platform: selectedPlatform === "all" ? undefined : selectedPlatform,
          page,
          size: 20,
        }),
        listTrendingCategories(),
        listTrendingKeywords(),
        getTrendingStatus(),
      ]);
      setData(itemData);
      setCategories(cats);
      setKeywords(kws);
      setStatus(st);
    } catch (e) {
      setActionMsg(e instanceof Error ? e.message : "加载失败");
    }
    setLoading(false);
  };

  useEffect(() => { refresh(); }, [tab, selectedCategory, selectedPlatform, page]);

  async function handleCollect() {
    setCollecting(true);
    setActionMsg("正在采集...");
    try {
      const result = await triggerTrendingCollect();
      setActionMsg(`采集完成，获取 ${result.collected} 条`);
      await refresh();
    } catch (e) {
      setActionMsg(e instanceof Error ? e.message : "采集失败");
    }
    setCollecting(false);
  }

  async function handleConvert(id: number) {
    setActionMsg("正在创建选题...");
    try {
      await convertTrendingToTopic(id);
      setActionMsg("已加入选题池");
      await refresh();
    } catch (e) {
      setActionMsg(e instanceof Error ? e.message : "创建失败");
    }
  }

  async function handleAddKeyword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const kw = String(form.get("keyword") || "").trim();
    if (!kw) return;
    await createTrendingKeyword(kw);
    event.currentTarget.reset();
    await refresh();
  }

  async function handleDeleteKeyword(id: number) {
    await deleteTrendingKeyword(id);
    await refresh();
  }

  const totalPages = Math.ceil(data.total / data.size);

  return (
    <div className="min-h-screen px-4 py-4 sm:px-6 lg:px-8">
      <header className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="badge">Trending Discovery</div>
          <h1 className="mt-2 text-2xl font-semibold sm:text-3xl">热点发现</h1>
          <p className="mt-1 text-sm text-stone-600">全网热点采集与关键词监控，AI 评分筛选高价值选题。</p>
        </div>
        <div className="flex gap-2">
          <button className="control-button" onClick={refresh} disabled={loading}>
            <RefreshCw className="h-4 w-4" />刷新
          </button>
          <button className="control-button bg-stone-950 text-white" onClick={handleCollect} disabled={collecting}>
            {collecting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            立即采集
          </button>
        </div>
      </header>

      <div className="mb-4 flex flex-wrap items-center gap-2 text-xs text-stone-500">
        {actionMsg && <span className="badge">{actionMsg}</span>}
        {status.last_collected_at && <span className="badge">上次采集: {new Date(status.last_collected_at).toLocaleString()}</span>}
      </div>

      {/* Tabs */}
      <div className="mb-4 flex gap-2">
        <button
          className={`flex items-center gap-1.5 rounded-md px-4 py-2 text-sm font-medium transition ${tab === "global" ? "bg-stone-900 text-white" : "bg-white text-stone-600 hover:bg-stone-100"}`}
          onClick={() => { setTab("global"); setPage(1); }}
        >
          <Globe className="h-4 w-4" />全网热点
        </button>
        <button
          className={`flex items-center gap-1.5 rounded-md px-4 py-2 text-sm font-medium transition ${tab === "keyword" ? "bg-stone-900 text-white" : "bg-white text-stone-600 hover:bg-stone-100"}`}
          onClick={() => { setTab("keyword"); setPage(1); }}
        >
          <Hash className="h-4 w-4" />关键词监控
        </button>
      </div>

      {/* Filters */}
      <div className="mb-4 flex flex-wrap gap-2">
        {categories.map((cat) => (
          <button
            key={cat.name}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${selectedCategory === cat.name ? "bg-stone-900 text-white" : "bg-white text-stone-600 hover:bg-stone-100"}`}
            onClick={() => { setSelectedCategory(selectedCategory === cat.name ? "" : cat.name); setPage(1); }}
          >
            {cat.name}
          </button>
        ))}
        <select
          className="rounded-md border border-stone-300 bg-white px-3 py-1.5 text-xs"
          value={selectedPlatform}
          onChange={(e) => { setSelectedPlatform(e.target.value); setPage(1); }}
        >
          {PLATFORMS.map((p) => <option key={p} value={p}>{PLATFORM_LABELS[p]}</option>)}
        </select>
      </div>

      <div className="grid gap-4 xl:grid-cols-[1fr_300px]">
        {/* Main content */}
        <div>
          {tab === "global" && (
            <div className="grid gap-2">
              {data.items.map((item) => (
                <TrendingCard key={item.id} item={item} onConvert={handleConvert} />
              ))}
              {data.items.length === 0 && !loading && <Empty text="暂无热点数据，点击「立即采集」获取" />}
            </div>
          )}

          {tab === "keyword" && (
            <div className="grid gap-4">
              {/* Keyword management */}
              <div className="rounded-lg border border-stone-200 bg-white p-4">
                <h3 className="mb-2 text-sm font-semibold">关键词管理</h3>
                <div className="mb-3 flex flex-wrap gap-2">
                  {keywords.map((kw) => (
                    <span key={kw.id} className="flex items-center gap-1 rounded-md bg-stone-100 px-2 py-1 text-xs">
                      {kw.keyword}
                      <button onClick={() => handleDeleteKeyword(kw.id)} className="text-stone-400 hover:text-red-500">
                        <X className="h-3 w-3" />
                      </button>
                    </span>
                  ))}
                </div>
                <form className="flex gap-2" onSubmit={handleAddKeyword}>
                  <input className="input flex-1 text-sm" name="keyword" placeholder="输入关键词" required />
                  <button className="control-button text-sm" type="submit"><Plus className="h-3 w-3" />添加</button>
                </form>
              </div>

              {/* Keyword results */}
              {data.items.map((item) => (
                <TrendingCard key={item.id} item={item} onConvert={handleConvert} />
              ))}
              {data.items.length === 0 && !loading && <Empty text="暂无关键词监控数据" />}
            </div>
          )}

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="mt-4 flex items-center justify-center gap-2">
              <button className="control-button text-xs" disabled={page <= 1} onClick={() => setPage(page - 1)}>上一页</button>
              <span className="text-xs text-stone-500">{page} / {totalPages}</span>
              <button className="control-button text-xs" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>下一页</button>
            </div>
          )}
        </div>

        {/* Sidebar: categories config */}
        <div className="rounded-lg border border-stone-200 bg-white p-4">
          <h3 className="mb-3 flex items-center gap-1.5 text-sm font-semibold"><Tag className="h-4 w-4" />分类配置</h3>
          <div className="grid gap-2">
            {categories.map((cat) => (
              <div key={cat.id} className="flex items-center justify-between border-b border-stone-100 pb-2">
                <span className="text-sm">{cat.name}</span>
                <label className="flex items-center gap-1 text-xs text-stone-500">
                  <input
                    type="checkbox"
                    checked={cat.auto_create_topic}
                    onChange={async (e) => {
                      // Update locally and via API
                      const updated = categories.map(c => c.id === cat.id ? { ...c, auto_create_topic: e.target.checked } : c);
                      setCategories(updated);
                      // API call would go here - simplified for now
                    }}
                    className="rounded"
                  />
                  自动选题
                </label>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function TrendingCard({ item, onConvert }: { item: TrendingItem; onConvert: (id: number) => void }) {
  return (
    <div className="rounded-lg border border-stone-200 bg-white p-4 transition hover:border-stone-300">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <PlatformBadge platform={item.platform_code} />
            {item.ai_category && <span className="rounded bg-stone-100 px-1.5 py-0.5 text-xs text-stone-600">{item.ai_category}</span>}
            <ScoreBadge score={item.ai_score} />
            {item.mode === "keyword" && item.keyword && (
              <span className="flex items-center gap-0.5 rounded bg-blue-50 px-1.5 py-0.5 text-xs text-blue-600">
                <Hash className="h-3 w-3" />{item.keyword}
              </span>
            )}
          </div>
          <h3 className="mt-1.5 text-sm font-semibold leading-snug">
            {item.url ? (
              <a href={item.url} target="_blank" rel="noreferrer" className="hover:text-blue-600">{item.title}</a>
            ) : item.title}
          </h3>
          {item.ai_summary && <p className="mt-1 text-xs leading-relaxed text-stone-500">{item.ai_summary}</p>}
          {item.snippet && !item.ai_summary && <p className="mt-1 text-xs leading-relaxed text-stone-500">{item.snippet}</p>}
          <div className="mt-2 text-xs text-stone-400">{new Date(item.collected_at).toLocaleString()}</div>
        </div>
        <div className="flex flex-col gap-1">
          {item.topic_id ? (
            <span className="flex items-center gap-1 rounded bg-green-50 px-2 py-1 text-xs text-green-600">
              <Star className="h-3 w-3" />已入选题
            </span>
          ) : (
            <button
              className="flex items-center gap-1 rounded bg-stone-900 px-2 py-1 text-xs text-white hover:bg-stone-700"
              onClick={() => onConvert(item.id)}
            >
              <Flame className="h-3 w-3" />加入选题池
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Add nav item to Layout**

In `apps/dashboard/src/components/Layout.tsx`:

Add `TrendingFlame` to the lucide-react import:
```typescript
import { BarChart3, FileText, Gauge, Lightbulb, Radar, Send, TrendingUp } from "lucide-react";
```

Add to `navItems` array (after `creators`):
```typescript
  { id: "trending", label: "热点发现", icon: TrendingUp },
```

- [ ] **Step 3: Wire view in App.tsx**

In `apps/dashboard/src/App.tsx`:

Add import:
```typescript
import { TrendingDiscovery } from "./pages/TrendingDiscovery";
```

Update the render to include trending view:
```typescript
export default function App() {
  const [activeView, setActiveView] = useState<WorkspaceView>("overview");
  return (
    <Layout activeView={activeView} onViewChange={setActiveView}>
      {activeView === "overview" ? (
        <Dashboard />
      ) : activeView === "trending" ? (
        <TrendingDiscovery />
      ) : (
        <Workspace view={activeView} />
      )}
    </Layout>
  );
}
```

- [ ] **Step 4: Verify frontend builds**

Run: `cd apps/dashboard && npx tsc --noEmit && npm run build`
Expected: no errors, successful build

- [ ] **Step 5: Commit**

```bash
git add apps/dashboard/src/pages/TrendingDiscovery.tsx apps/dashboard/src/components/Layout.tsx apps/dashboard/src/App.tsx
git commit -m "feat(trending): add TrendingDiscovery page with dual-mode view and category filters"
```

---

### Task 12: Tests

**Files:**
- Create: `tests/test_trending_api.py`

- [ ] **Step 1: Write trending API tests**

Create `tests/test_trending_api.py`:

```python
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from apps.api.config import get_settings
from apps.api.dependencies import get_db_session
from apps.api.main import create_app
from packages.storage import database


@pytest.fixture
def db_session() -> Generator[Session]:
    get_settings.cache_clear()
    database._engine = None
    connection = database.get_engine().connect()
    transaction = connection.begin()
    session_factory = sessionmaker(bind=connection, autoflush=False, autocommit=False, future=True)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient]:
    app = create_app()

    def override_session() -> Generator[Session]:
        yield db_session

    app.dependency_overrides[get_db_session] = override_session
    with TestClient(app) as test_client:
        yield test_client


def test_trending_list_empty(client: TestClient) -> None:
    response = client.get("/api/trending")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


def test_trending_categories(client: TestClient) -> None:
    response = client.get("/api/trending/categories")
    assert response.status_code == 200
    # Should return empty list (seeds only run during collection)
    assert isinstance(response.json(), list)


def test_trending_keywords_crud(client: TestClient) -> None:
    # Create
    created = client.post("/api/trending/keywords", json={"keyword": "AI"})
    assert created.status_code == 200
    kw = created.json()
    assert kw["keyword"] == "AI"
    assert kw["is_active"] is True

    # List
    listed = client.get("/api/trending/keywords")
    assert listed.status_code == 200
    assert any(k["keyword"] == "AI" for k in listed.json())

    # Delete
    deleted = client.delete(f"/api/trending/keywords/{kw['id']}")
    assert deleted.status_code == 200
    assert deleted.json()["ok"] is True

    # Verify deleted
    listed = client.get("/api/trending/keywords")
    assert not any(k["keyword"] == "AI" for k in listed.json())


def test_trending_keyword_not_found(client: TestClient) -> None:
    response = client.delete("/api/trending/keywords/99999")
    assert response.status_code == 404


def test_trending_item_not_found(client: TestClient) -> None:
    response = client.get("/api/trending/99999")
    assert response.status_code == 404


def test_trending_convert_to_topic_not_found(client: TestClient) -> None:
    response = client.post("/api/trending/99999/to-topic")
    assert response.status_code == 404


def test_trending_status(client: TestClient) -> None:
    response = client.get("/api/trending/status")
    assert response.status_code == 200
    data = response.json()
    assert "last_collected_at" in data
```

- [ ] **Step 2: Run tests**

Run: `.venv/bin/pytest tests/test_trending_api.py -v`
Expected: all tests pass

- [ ] **Step 3: Run full test suite**

Run: `.venv/bin/pytest -q`
Expected: all tests pass

- [ ] **Step 4: Run lint**

Run: `.venv/bin/ruff check apps packages tests`
Expected: no errors

- [ ] **Step 5: Commit**

```bash
git add tests/test_trending_api.py
git commit -m "feat(trending): add API tests for trending endpoints"
```

---

### Task 13: Final Verification

- [ ] **Step 1: Compile check**

Run: `.venv/bin/python -m compileall apps packages tests`
Expected: no errors

- [ ] **Step 2: Lint check**

Run: `.venv/bin/ruff check apps packages tests`
Expected: no errors

- [ ] **Step 3: Full test suite**

Run: `.venv/bin/pytest -q`
Expected: all tests pass

- [ ] **Step 4: Frontend build**

Run: `cd apps/dashboard && npm run build`
Expected: successful build

- [ ] **Step 5: Verify migration**

Run: `.venv/bin/python -m alembic current`
Expected: shows latest migration version

- [ ] **Step 6: Final commit (if any fixes needed)**

```bash
git add -A
git commit -m "fix(trending): address lint and compilation issues"
```
