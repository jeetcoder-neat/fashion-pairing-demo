"""HTTP contracts for assigning saved outfits to calendar days."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel

from fashion_pairing_api.api.wardrobe.outfits import OutfitResponse


class CalendarDayCreate(BaseModel):
    outfit_id: UUID


class CalendarDayResponse(BaseModel):
    calendar_date: date
    outfit: OutfitResponse
    created_at: datetime
    updated_at: datetime
