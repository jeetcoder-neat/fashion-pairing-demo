"""Pydantic contracts for pair evaluation."""

from typing import Literal

from pydantic import BaseModel, Field

from fashion_pairing_api.models.items import Bottom, Top


class PairRequest(BaseModel):
    top: Top
    bottom: Bottom


class PairResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    verdict: Literal["good", "okay", "poor"]
    explanation: str = Field(min_length=1, max_length=400)
