"""FastAPI routes and Gemini client lifecycle."""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from google import genai
from google.genai import errors
from pydantic import ValidationError

from fashion_pairing_api.llm import FashionLLM
from fashion_pairing_api.schemas import (
    MatchRequest,
    MatchResponse,
    RecommendRequest,
    RecommendResponse,
)

logger = logging.getLogger(__name__)
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key) if api_key else None
    app.state.fashion_llm = FashionLLM(client) if client else None
    try:
        yield
    finally:
        if client:
            client.close()


app = FastAPI(title="Fashion Pairing API", version="0.3.0", lifespan=lifespan)


def _run_llm(request: Request, method: str, *items):
    llm = request.app.state.fashion_llm
    if llm is None:
        raise HTTPException(status_code=503, detail="Set GEMINI_API_KEY to enable matching.")
    try:
        return getattr(llm, method)(*items)
    except errors.APIError as error:
        logger.error("Gemini API failure code=%s: %s", error.code, error.message)
        raise HTTPException(status_code=502, detail="Gemini request failed.") from error
    except ValidationError as error:
        logger.warning("Gemini returned invalid %s data: %s", method, error.errors(include_input=False))
        raise HTTPException(status_code=502, detail=f"Gemini returned an invalid {method} result.") from error


@app.post("/match", response_model=MatchResponse)
def match_items(request: MatchRequest, http_request: Request) -> MatchResponse:
    return _run_llm(http_request, "match", request.top, request.bottom)


@app.post("/recommend", response_model=RecommendResponse)
def recommend_item(request: RecommendRequest, http_request: Request) -> RecommendResponse:
    result = _run_llm(http_request, "recommend", request.item_x)
    if result.item_y.category == request.item_x.category:
        logger.warning("Gemini recommendation returned the same category as Item X")
        raise HTTPException(status_code=502, detail="Gemini returned an invalid recommendation.")
    return result
