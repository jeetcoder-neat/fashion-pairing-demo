"""HTTP contracts for saved wardrobe outfits."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from fashion_pairing_api.api.wardrobe.schemas import GarmentResponse


class OutfitCreate(BaseModel):
    shirt_id: UUID
    pants_id: UUID
    name: str | None = Field(default=None, max_length=80)
    image_data: str | None = Field(default=None, max_length=7 * 1024 * 1024)
    image_mime_type: Literal["image/jpeg", "image/png", "image/webp"] | None = None

    @model_validator(mode="after")
    def validate_image_fields(self):
        if (self.image_data is None) != (self.image_mime_type is None):
            raise ValueError("image_data and image_mime_type must be provided together")
        return self


class OutfitResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    created_at: datetime
    shirt: GarmentResponse
    pants: GarmentResponse
    image_url: str | None = None
    image_message: str | None = None
