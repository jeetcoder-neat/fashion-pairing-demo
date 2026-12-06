"""HTTP contracts for saved wardrobe outfits."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from fashion_pairing_api.api.wardrobe.schemas import GarmentResponse


class OutfitCreate(BaseModel):
    shirt_id: UUID
    pants_id: UUID
    name: str | None = Field(default=None, max_length=80)


class OutfitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    created_at: datetime
    shirt: GarmentResponse
    pants: GarmentResponse
