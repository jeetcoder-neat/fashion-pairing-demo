"""Single-endpoint FastAPI service backed by Gemini structured output."""

import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field, ValidationError

app = FastAPI(title="Fashion Pairing API", version="0.2.0")
load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class Top(BaseModel):
    category: Literal["top"]
    color: str | None
    pattern: str | None
    formality: str | None


class Bottom(BaseModel):
    category: Literal["bottom"]
    color: str | None
    pattern: str | None
    formality: str | None


class MatchRequest(BaseModel):
    top: Top
    bottom: Bottom


class MatchResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    verdict: Literal["good", "okay", "poor"]
    explanation: str = Field(min_length=1, max_length=400)


@app.post("/match", response_model=MatchResponse)
def match_items(request: MatchRequest) -> MatchResponse:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=503, detail="Set GEMINI_API_KEY to enable matching.")

    prompt = (
        "Judge how well this top and bottom work together as one outfit. "
        "Use only the supplied metadata; be concise and avoid claiming objective taste. "
        "Use score 70-100 for good, 40-69 for okay, and 0-39 for poor.\n"
        f"Top: {request.top.model_dump_json()}\n"
        f"Bottom: {request.bottom.model_dump_json()}"
    )
    try:
        response = genai.Client(api_key=api_key).models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=MatchResponse,
                temperature=0,
            ),
        )
        return MatchResponse.model_validate_json(response.text or "")
    except errors.APIError as error:
        raise HTTPException(status_code=502, detail="Gemini matching request failed.") from error
    except ValidationError as error:
        raise HTTPException(status_code=502, detail="Gemini returned an invalid match result.") from error
