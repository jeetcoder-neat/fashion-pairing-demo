"""HTTP contracts for reviewing saved wardrobe garment pairs."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from fashion_pairing_api.api.pair.schemas import PairResponse


class PairingReviewRequest(BaseModel):
    shirt_id: UUID
    pants_id: UUID
    mannequin: Literal["female", "male"] = "female"


class PairingReviewResponse(PairResponse):
    suggested_outfit_name: str
    image_data: str | None = None
    image_mime_type: str | None = None
    image_message: str | None = None
