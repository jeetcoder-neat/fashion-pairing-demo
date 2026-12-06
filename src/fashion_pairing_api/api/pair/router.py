"""HTTP route for evaluating a top-bottom pair."""

from fastapi import APIRouter, Request

from fashion_pairing_api.api.common.llm import get_fashion_llm, run_llm
from fashion_pairing_api.api.pair.schemas import PairRequest, PairResponse

router = APIRouter(tags=["pair"])


@router.post("/match", response_model=PairResponse)
def match_items(request: PairRequest, http_request: Request) -> PairResponse:
    llm = get_fashion_llm(http_request)
    request_id = http_request.state.request_id
    return run_llm("match", lambda: llm.match(request.top, request.bottom, request_id), request_id)
