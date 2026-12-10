"""HTTP contracts for the outfit-of-the-day rotation."""

from datetime import date
from uuid import UUID

from pydantic import BaseModel

from fashion_pairing_api.api.wardrobe.outfits import OutfitResponse


class WearOutfitRequest(BaseModel):
    outfit_id: UUID
    worn_date: date


class OOTDResponse(BaseModel):
    date: date
    outfit: OutfitResponse | None
