"""HTTP route for recommending a complementary item."""

import logging

from fastapi import APIRouter, HTTPException, Request

from fashion_pairing_api.api.common.llm import get_fashion_llm, run_llm
from fashion_pairing_api.api.recommend.schemas import RecommendRequest, RecommendResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["recommend"])


@router.post("/recommend", response_model=RecommendResponse)
def recommend_item(request: RecommendRequest, http_request: Request) -> RecommendResponse:
    llm = get_fashion_llm(http_request)
    request_id = http_request.state.request_id
    result = run_llm("recommend", lambda: llm.recommend(request.item_x, request_id), request_id)
    if result.item_y.category == request.item_x.category:
        logger.warning("Gemini recommendation returned the same category as Item X")
        raise HTTPException(status_code=502, detail="Gemini returned an invalid recommendation.")
    return result
