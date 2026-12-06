"""HTTP contracts for reviewing saved wardrobe garment pairs."""

from uuid import UUID

from pydantic import BaseModel


class PairingReviewRequest(BaseModel):
    shirt_id: UUID
    pants_id: UUID
