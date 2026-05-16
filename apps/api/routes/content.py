from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from apps.api.dependencies import get_db_session
from packages.core.content.service import ContentService
from packages.core.entities import (
    ContentDraftCreate,
    ContentDraftRead,
    ContentDraftUpdate,
    ContentVariantCreate,
    ContentVariantRead,
    ContentVariantStatusUpdate,
)

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]


@router.post("/topics/{topic_id}/drafts", response_model=ContentDraftRead)
async def create_draft(topic_id: int, payload: ContentDraftCreate, session: DbSession) -> ContentDraftRead:
    draft = ContentService(session).create_draft(topic_id, payload)
    if draft is None:
        raise HTTPException(status_code=404, detail="topic not found")
    session.commit()
    return draft


@router.get("/drafts", response_model=list[ContentDraftRead])
async def list_drafts(session: DbSession, topic_id: int | None = None) -> list[ContentDraftRead]:
    return ContentService(session).list_drafts(topic_id)


@router.get("/drafts/{draft_id}", response_model=ContentDraftRead)
async def get_draft(draft_id: int, session: DbSession) -> ContentDraftRead:
    draft = ContentService(session).get_draft(draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="draft not found")
    return draft


@router.patch("/drafts/{draft_id}", response_model=ContentDraftRead)
async def update_draft(draft_id: int, payload: ContentDraftUpdate, session: DbSession) -> ContentDraftRead:
    draft = ContentService(session).update_draft(draft_id, payload)
    if draft is None:
        raise HTTPException(status_code=404, detail="draft not found")
    session.commit()
    return draft


@router.post("/drafts/{draft_id}/variants", response_model=ContentVariantRead)
async def create_variant(
    draft_id: int,
    payload: ContentVariantCreate,
    session: DbSession,
) -> ContentVariantRead:
    variant = ContentService(session).create_variant(draft_id, payload)
    if variant is None:
        raise HTTPException(status_code=404, detail="draft not found")
    session.commit()
    return variant


@router.get("/variants", response_model=list[ContentVariantRead])
async def list_variants(session: DbSession, draft_id: int | None = None) -> list[ContentVariantRead]:
    return ContentService(session).list_variants(draft_id)


@router.patch("/variants/{variant_id}/status", response_model=ContentVariantRead)
async def update_variant_status(
    variant_id: int,
    payload: ContentVariantStatusUpdate,
    session: DbSession,
) -> ContentVariantRead:
    variant = ContentService(session).update_variant_status(variant_id, payload.status)
    if variant is None:
        raise HTTPException(status_code=404, detail="variant not found")
    session.commit()
    return variant
