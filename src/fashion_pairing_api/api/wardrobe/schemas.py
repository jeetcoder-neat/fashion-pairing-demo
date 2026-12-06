"""HTTP contracts for wardrobe garment operations."""

from typing import Literal
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from fashion_pairing_api.domain.wardrobe.types import GarmentType


class GarmentCreate(BaseModel):
    garment_type: GarmentType
    color: str | None = Field(default=None, max_length=40)
    pattern: str | None = Field(default=None, max_length=40)
    formality: str | None = Field(default=None, max_length=40)
    mannequin: Literal["female", "male"] = "female"


class GarmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(validation_alias="garment_id")
    garment_type: GarmentType
    color: str | None
    pattern: str | None
    formality: str | None
    image_url: str | None = None
    mannequin: str | None = None
    created_at: datetime
