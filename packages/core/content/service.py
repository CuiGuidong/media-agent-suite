from sqlalchemy.orm import Session

from packages.core.entities import (
    ContentDraftCreate,
    ContentDraftRead,
    ContentDraftUpdate,
    ContentVariantCreate,
    ContentVariantRead,
    ContentVariantStatus,
)
from packages.storage.repositories import ContentRepository, TopicRepository


class ContentService:
    def __init__(self, session: Session) -> None:
        self.repository = ContentRepository(session)
        self.topics = TopicRepository(session)

    def create_draft(self, topic_id: int, payload: ContentDraftCreate) -> ContentDraftRead | None:
        if self.topics.get(topic_id) is None:
            return None
        draft = self.repository.create_draft(topic_id, payload)
        return ContentDraftRead.model_validate(draft)

    def get_draft(self, draft_id: int) -> ContentDraftRead | None:
        draft = self.repository.get_draft(draft_id)
        if draft is None:
            return None
        return ContentDraftRead.model_validate(draft)

    def list_drafts(self, topic_id: int | None = None) -> list[ContentDraftRead]:
        return [ContentDraftRead.model_validate(draft) for draft in self.repository.list_drafts(topic_id)]

    def update_draft(self, draft_id: int, payload: ContentDraftUpdate) -> ContentDraftRead | None:
        draft = self.repository.get_draft(draft_id)
        if draft is None:
            return None
        draft = self.repository.update_draft(draft, payload)
        return ContentDraftRead.model_validate(draft)

    def create_variant(self, draft_id: int, payload: ContentVariantCreate) -> ContentVariantRead | None:
        if self.repository.get_draft(draft_id) is None:
            return None
        variant = self.repository.create_variant(draft_id, payload)
        return ContentVariantRead.model_validate(variant)

    def list_variants(self, draft_id: int | None = None) -> list[ContentVariantRead]:
        return [ContentVariantRead.model_validate(variant) for variant in self.repository.list_variants(draft_id)]

    def update_variant_status(
        self,
        variant_id: int,
        status: ContentVariantStatus,
    ) -> ContentVariantRead | None:
        variant = self.repository.get_variant(variant_id)
        if variant is None:
            return None
        variant = self.repository.update_variant_status(variant, status)
        return ContentVariantRead.model_validate(variant)
