from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from apps.api.dependencies import get_db_session
from packages.core.entities import TopicCreate, TopicRead, TopicStatus, TopicStatusUpdate, TopicUpdate
from packages.core.topics.service import TopicService

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]


@router.get("", response_model=list[TopicRead])
async def list_topics(session: DbSession) -> list[TopicRead]:
    return TopicService(session).list_topics()


@router.post("", response_model=TopicRead)
async def create_topic(payload: TopicCreate, session: DbSession) -> TopicRead:
    topic = TopicService(session).create_topic(payload)
    session.commit()
    return topic


@router.get("/{topic_id}", response_model=TopicRead)
async def get_topic(topic_id: int, session: DbSession) -> TopicRead:
    topic = TopicService(session).get_topic(topic_id)
    if topic is None:
        raise HTTPException(status_code=404, detail="topic not found")
    return topic


@router.patch("/{topic_id}", response_model=TopicRead)
async def update_topic(topic_id: int, payload: TopicUpdate, session: DbSession) -> TopicRead:
    topic = TopicService(session).update_topic(topic_id, payload)
    if topic is None:
        raise HTTPException(status_code=404, detail="topic not found")
    session.commit()
    return topic


@router.patch("/{topic_id}/status", response_model=TopicRead)
async def update_topic_status(topic_id: int, payload: TopicStatusUpdate, session: DbSession) -> TopicRead:
    topic = TopicService(session).update_status(topic_id, payload.status)
    if topic is None:
        raise HTTPException(status_code=404, detail="topic not found")
    session.commit()
    return topic


@router.post("/{topic_id}/approve", response_model=TopicRead)
async def approve_topic(topic_id: int, session: DbSession) -> TopicRead:
    topic = TopicService(session).update_status(topic_id, TopicStatus.APPROVED)
    if topic is None:
        raise HTTPException(status_code=404, detail="topic not found")
    session.commit()
    return topic


@router.post("/{topic_id}/archive", response_model=TopicRead)
async def archive_topic(topic_id: int, session: DbSession) -> TopicRead:
    topic = TopicService(session).update_status(topic_id, TopicStatus.ARCHIVED)
    if topic is None:
        raise HTTPException(status_code=404, detail="topic not found")
    session.commit()
    return topic
