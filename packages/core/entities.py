from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PlatformCode(StrEnum):
    XIAOHONGSHU = "xiaohongshu"
    WEIBO = "weibo"
    X = "x"
    ZHIHU = "zhihu"
    WECHAT = "wechat"
    BILIBILI = "bilibili"
    DOUYIN = "douyin"
    REDDIT = "reddit"


class TopicStatus(StrEnum):
    IDEA = "idea"
    EVALUATING = "evaluating"
    APPROVED = "approved"
    DRAFTING = "drafting"
    READY_TO_PUBLISH = "ready_to_publish"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class ContentVariantStatus(StrEnum):
    DRAFT = "draft"
    REVIEWING = "reviewing"
    APPROVED = "approved"
    QUEUED = "queued"
    PUBLISHED = "published"
    ABANDONED = "abandoned"


class PublishTaskStatus(StrEnum):
    CREATED = "created"
    PREPARING = "preparing"
    WAITING_HUMAN_CONFIRM = "waiting_human_confirm"
    PUBLISHED = "published"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TopicCreate(BaseModel):
    title: str = Field(min_length=1)
    source_type: str = "manual"
    source_url: str | None = None
    target_audience: str | None = None
    angle: str | None = None
    notes: str | None = None


class TopicUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1)
    source_type: str | None = None
    source_url: str | None = None
    target_audience: str | None = None
    angle: str | None = None
    status: TopicStatus | None = None
    notes: str | None = None


class TopicRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source_type: str
    source_url: str | None = None
    target_audience: str | None = None
    angle: str | None = None
    status: TopicStatus
    notes: str | None = None
    created_at: datetime


class TopicStatusUpdate(BaseModel):
    status: TopicStatus


class ContentDraftCreate(BaseModel):
    outline: str | None = None
    draft_text: str | None = None
    revision_text: str | None = None
    status: str = "draft"
    created_by: str = "user"


class ContentDraftUpdate(BaseModel):
    outline: str | None = None
    draft_text: str | None = None
    revision_text: str | None = None
    status: str | None = None


class ContentDraftRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_id: int
    outline: str | None = None
    draft_text: str | None = None
    revision_text: str | None = None
    status: str
    created_by: str
    created_at: datetime


class ContentVariantCreate(BaseModel):
    platform_code: PlatformCode
    title: str = Field(min_length=1)
    body: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    cover_suggestion: str | None = None
    image_suggestions: list[str] = Field(default_factory=list)
    status: ContentVariantStatus = ContentVariantStatus.DRAFT


class ContentVariantStatusUpdate(BaseModel):
    status: ContentVariantStatus


class ContentVariantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    draft_id: int
    platform_code: PlatformCode
    title: str
    body: str
    tags: list[str] = Field(default_factory=list)
    cover_suggestion: str | None = None
    image_suggestions: list[str] = Field(default_factory=list)
    status: ContentVariantStatus

    @field_validator("tags", "image_suggestions", mode="before")
    @classmethod
    def empty_list_for_null_json(cls, value: Any) -> Any:
        return [] if value is None else value


class PublishTaskCreate(BaseModel):
    content_variant_id: int
    account_id: int


class PublishTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    content_variant_id: int
    account_id: int
    platform_code: PlatformCode
    scheduled_at: datetime | None = None
    status: PublishTaskStatus
    bridge_request: dict[str, Any] | None = None
    bridge_response: dict[str, Any] | None = None
    error_message: str | None = None


class ContentVariantPayload(BaseModel):
    platform_code: PlatformCode
    title: str
    body: str
    tags: list[str] = Field(default_factory=list)
    images: list[str] = Field(default_factory=list)


class PublishPrepareResult(BaseModel):
    task_id: int
    status: PublishTaskStatus
    platform_code: PlatformCode
    bridge_result: dict[str, Any] = Field(default_factory=dict)


class MetricSnapshotPayload(BaseModel):
    collected_at: datetime
    views: int | None = None
    likes: int | None = None
    comments: int | None = None
    shares: int | None = None
    favorites: int | None = None
    followers: int | None = None
    raw_payload: dict[str, Any] = Field(default_factory=dict)


class PublishedPostCreate(BaseModel):
    platform_code: PlatformCode
    account_id: int
    post_url: str
    publish_task_id: int | None = None
    external_post_id: str | None = None
    published_at: datetime | None = None
    title: str | None = None
    status: str = "active"


class PublishedPostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    publish_task_id: int | None = None
    platform_code: PlatformCode
    account_id: int
    post_url: str
    external_post_id: str | None = None
    published_at: datetime | None = None
    title: str | None = None
    status: str


class MetricSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    published_post_id: int
    collected_at: datetime
    views: int | None = None
    likes: int | None = None
    comments: int | None = None
    shares: int | None = None
    favorites: int | None = None
    followers: int | None = None
    raw_payload: dict[str, Any] | None = None


class CreatorWatchCreate(BaseModel):
    platform_code: PlatformCode
    nickname: str = Field(min_length=1)
    profile_url: str = Field(min_length=1)
    avatar_url: str | None = None
    bio: str | None = None
    followers: int | None = None
    following: int | None = None
    total_likes: int | None = None
    reason: str | None = None
    tags: list[str] = Field(default_factory=list)


class CreatorWatchUpdate(BaseModel):
    nickname: str | None = Field(default=None, min_length=1)
    reason: str | None = None
    tags: list[str] | None = None
    status: str | None = None


class CreatorWatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    platform_code: PlatformCode
    nickname: str
    avatar_url: str | None = None
    bio: str | None = None
    profile_url: str
    followers: int | None = None
    following: int | None = None
    total_likes: int | None = None
    reason: str | None = None
    tags: list[str] | None = None
    status: str
    last_collected_at: datetime | None = None
    created_at: datetime | None = None

    @field_validator("tags", mode="before")
    @classmethod
    def empty_list_for_null_json(cls, value: Any) -> Any:
        return [] if value is None else value


class ResolveUrlRequest(BaseModel):
    url: str = Field(min_length=1)


class ResolveUrlResponse(BaseModel):
    platform_code: PlatformCode
    profile_url: str
    nickname: str | None = None
    avatar_url: str | None = None
    bio: str | None = None
    followers: int | None = None
    following: int | None = None
    total_likes: int | None = None
    posts_count: int | None = None


class CreatorProfileSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    creator_watch_id: int
    collected_at: datetime
    followers: int | None = None
    following: int | None = None
    total_likes: int | None = None
    posts_count: int | None = None


class CreatorPostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    creator_watch_id: int
    platform_code: PlatformCode
    post_url: str
    title: str | None = None
    body_excerpt: str | None = None
    content_type: str = "text"
    body_full: str | None = None
    published_at: datetime | None = None
    metrics: dict[str, Any] | None = None
    raw_payload: dict[str, Any] | None = None
    collected_at: datetime | None = None


class CreatorPostSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    creator_post_id: int
    collected_at: datetime
    views: int | None = None
    likes: int | None = None
    comments: int | None = None
    shares: int | None = None
    favorites: int | None = None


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
