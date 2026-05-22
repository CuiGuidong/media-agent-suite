from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from apps.api.config import get_settings
from packages.agents.review_agent import ReviewAgent
from packages.core.reviews.service import ReviewService
from packages.storage.database import get_session

router = APIRouter()


class ReviewRequest(BaseModel):
    published_post_id: int


@router.post("/ai/review/post-performance")
async def review_post_performance(body: ReviewRequest):
    session = get_session()
    try:
        settings = get_settings()
        agent = ReviewAgent(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
        )
        service = ReviewService(session=session, agent=agent)
        result = await service.review_post(body.published_post_id)
        if result is None:
            raise HTTPException(status_code=404, detail="published post not found")
        if result.snapshots_used == 0:
            raise HTTPException(
                status_code=400, detail="no metric snapshots for this post"
            )
        return {"ok": True, "data": result.to_dict()}
    finally:
        session.close()
