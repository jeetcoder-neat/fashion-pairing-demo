"""Plan one saved outfit on a user's calendar date."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from supabase import Client

from fashion_pairing_api.api.common.supabase import get_current_user_id, get_supabase
from fashion_pairing_api.api.wardrobe.calendar import CalendarDayCreate, CalendarDayResponse
from fashion_pairing_api.api.wardrobe.responses import outfit_response
from fashion_pairing_api.repositories.calendar import CalendarRepository
from fashion_pairing_api.repositories.outfit_images import OutfitImageRepository
from fashion_pairing_api.repositories.outfits import OutfitRepository

router = APIRouter(prefix="/wardrobe/calendar", tags=["calendar"])


@router.get("", response_model=list[CalendarDayResponse])
def list_calendar_days(
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
    start_date: Annotated[date, Query()],
    end_date: Annotated[date, Query()],
) -> list[CalendarDayResponse]:
    _validate_range(start_date, end_date)
    days = CalendarRepository(client).list_for_user(user_id, start_date, end_date)
    if not days:
        return []
    images = OutfitImageRepository(client)
    outfits = {
        str(row["id"]): outfit_response(row, images)
        for row in OutfitRepository(client).list_for_user(user_id)
    }
    return [
        CalendarDayResponse(
            calendar_date=day["calendar_date"],
            outfit=outfits[str(day["outfit_id"])],
            created_at=day["created_at"],
            updated_at=day["updated_at"],
        )
        for day in days
    ]


@router.put("/{calendar_date}", response_model=CalendarDayResponse)
def assign_outfit_to_day(
    calendar_date: date,
    request: CalendarDayCreate,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> CalendarDayResponse:
    images = OutfitImageRepository(client)
    outfits = {str(row["id"]): row for row in OutfitRepository(client).list_for_user(user_id)}
    outfit = outfits.get(str(request.outfit_id))
    if not outfit:
        raise HTTPException(status_code=404, detail="Saved outfit not found.")

    day = CalendarRepository(client).assign(
        user_id, calendar_date, str(request.outfit_id)
    )
    return CalendarDayResponse(
        calendar_date=calendar_date,
        outfit=outfit_response(outfit, images),
        created_at=day["created_at"],
        updated_at=day["updated_at"],
    )


@router.delete("/{calendar_date}", status_code=status.HTTP_204_NO_CONTENT)
def remove_outfit_from_day(
    calendar_date: date,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> Response:
    if not CalendarRepository(client).remove(user_id, calendar_date):
        raise HTTPException(status_code=404, detail="No outfit is planned for this date.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _validate_range(start_date: date, end_date: date) -> None:
    if end_date < start_date:
        raise HTTPException(status_code=422, detail="end_date must be on or after start_date.")
    if (end_date - start_date).days > 62:
        raise HTTPException(status_code=422, detail="Calendar range cannot exceed 63 days.")
