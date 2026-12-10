"""Recommend a saved outfit using simple least-recently-worn rotation."""

import random
from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from supabase import Client

from fashion_pairing_api.api.common.supabase import get_current_user_id, get_supabase
from fashion_pairing_api.api.wardrobe.ootd import OOTDResponse, WearOutfitRequest
from fashion_pairing_api.api.wardrobe.responses import outfit_response
from fashion_pairing_api.repositories.calendar import CalendarRepository
from fashion_pairing_api.repositories.outfit_images import OutfitImageRepository
from fashion_pairing_api.repositories.outfit_rotation import OutfitRotationRepository
from fashion_pairing_api.repositories.outfits import OutfitRepository

router = APIRouter(prefix="/wardrobe/ootd", tags=["ootd"])


@router.get("", response_model=OOTDResponse)
def recommend_ootd(
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
    recommendation_date: Annotated[date | None, Query(alias="date")] = None,
    exclude_outfit_id: UUID | None = None,
) -> OOTDResponse:
    recommendation_date = recommendation_date or date.today()
    outfits = OutfitRepository(client).list_for_user(user_id)
    planned = CalendarRepository(client).list_for_user(
        user_id, recommendation_date, recommendation_date
    )
    planned_ids = {str(day["outfit_id"]) for day in planned}
    excluded_ids = planned_ids | ({str(exclude_outfit_id)} if exclude_outfit_id else set())
    candidates = [row for row in outfits if str(row["id"]) not in excluded_ids]

    if not candidates:
        return OOTDResponse(date=recommendation_date, outfit=None)

    last_worn = OutfitRotationRepository(client).last_worn_dates(user_id)
    oldest_wear_date = min(
        last_worn.get(str(row["id"]), date.min) for row in candidates
    )
    least_recently_worn = [
        row
        for row in candidates
        if last_worn.get(str(row["id"]), date.min) == oldest_wear_date
    ]
    candidate = random.choice(least_recently_worn)
    return OOTDResponse(
        date=recommendation_date,
        outfit=outfit_response(candidate, OutfitImageRepository(client)),
    )


@router.post("/wear", status_code=status.HTTP_204_NO_CONTENT)
def mark_ootd_worn(
    request: WearOutfitRequest,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> None:
    outfit_ids = {str(row["id"]) for row in OutfitRepository(client).list_for_user(user_id)}
    if str(request.outfit_id) not in outfit_ids:
        raise HTTPException(status_code=404, detail="Saved outfit not found.")
    OutfitRotationRepository(client).mark_worn(
        user_id, str(request.outfit_id), request.worn_date
    )
