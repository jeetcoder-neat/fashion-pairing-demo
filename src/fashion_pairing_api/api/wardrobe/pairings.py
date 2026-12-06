"""HTTP contracts for reviewing saved wardrobe garment pairs."""

from uuid import UUID

from pydantic import BaseModel

from fashion_pairing_api.api.pair.schemas import PairResponse


class PairingReviewRequest(BaseModel):
    shirt_id: UUID
    pants_id: UUID


class PairingReviewResponse(PairResponse):
    suggested_outfit_name: str
