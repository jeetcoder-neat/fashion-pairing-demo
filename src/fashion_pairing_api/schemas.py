"""Request and response contracts for the API."""

from typing import Literal

from pydantic import BaseModel, Field


class ItemMetadata(BaseModel):
    category: Literal["top", "bottom"]
    color: str | None
    pattern: str | None
    formality: str | None


class Top(ItemMetadata):
    category: Literal["top"]


class Bottom(ItemMetadata):
    category: Literal["bottom"]


class MatchRequest(BaseModel):
    top: Top
    bottom: Bottom


class MatchResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    verdict: Literal["good", "okay", "poor"]
    explanation: str = Field(min_length=1, max_length=400)


class RecommendRequest(BaseModel):
    item_x: ItemMetadata


class RecommendedItem(ItemMetadata):
    pass


class RecommendResponse(BaseModel):
    item_y: RecommendedItem
    explanation: str = Field(min_length=1, max_length=400)
