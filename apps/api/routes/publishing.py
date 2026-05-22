from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from apps.api.dependencies import get_browser_bridge_client, get_db_session
from packages.core.entities import PublishPrepareResult, PublishTaskCreate, PublishTaskRead
from packages.core.publishing.service import PublishingService
from packages.integrations.browser_bridge.client import BrowserBridgeClient

router = APIRouter()
DbSession = Annotated[Session, Depends(get_db_session)]
BridgeClient = Annotated[BrowserBridgeClient, Depends(get_browser_bridge_client)]


@router.post("", response_model=PublishTaskRead)
async def create_publish_task(payload: PublishTaskCreate, session: DbSession, bridge: BridgeClient) -> PublishTaskRead:
    try:
        task = PublishingService(session, bridge).create_task(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    session.commit()
    return task


@router.get("", response_model=list[PublishTaskRead])
async def list_publish_tasks(session: DbSession, bridge: BridgeClient) -> list[PublishTaskRead]:
    return PublishingService(session, bridge).list_tasks()


@router.get("/{task_id}", response_model=PublishTaskRead)
async def get_publish_task(task_id: int, session: DbSession, bridge: BridgeClient) -> PublishTaskRead:
    task = PublishingService(session, bridge).get_task(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="publish task not found")
    return task


@router.post("/{task_id}/prepare", response_model=PublishPrepareResult)
async def prepare_publish_task(task_id: int, session: DbSession, bridge: BridgeClient) -> PublishPrepareResult:
    service = PublishingService(session, bridge)
    try:
        result = await service.prepare_publish(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    session.commit()
    return result
