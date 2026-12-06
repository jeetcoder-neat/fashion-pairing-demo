"""Pydantic contracts for complementary item recommendations."""

from pydantic import BaseModel, Field

from fashion_pairing_api.models.items import ItemMetadata


class RecommendRequest(BaseModel):
    item_x: ItemMetadata


class RecommendedItem(ItemMetadata):
    pass


class RecommendResponse(BaseModel):
    item_y: RecommendedItem
    explanation: str = Field(min_length=1, max_length=400)
