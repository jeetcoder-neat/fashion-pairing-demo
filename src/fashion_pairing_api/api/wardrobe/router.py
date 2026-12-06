"""View, add, and delete garments in the authenticated user's wardrobe."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status

from fashion_pairing_api.api.common.supabase import get_current_user_id, get_supabase
from fashion_pairing_api.api.wardrobe.schemas import GarmentCreate, GarmentResponse
from fashion_pairing_api.repositories.garments import GarmentInUseError, GarmentRepository
from supabase import Client

router = APIRouter(prefix="/wardrobe/garments", tags=["wardrobe"])


@router.get("", response_model=list[GarmentResponse])
def list_garments(
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> list[GarmentResponse]:
    rows = GarmentRepository(client).list_for_user(user_id)
    return [GarmentResponse.model_validate(row) for row in rows]


@router.post("", response_model=GarmentResponse, status_code=status.HTTP_201_CREATED)
def add_garment(
    garment: GarmentCreate,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> GarmentResponse:
    row = GarmentRepository(client).add_for_user(user_id, garment.model_dump(mode="json"))
    return GarmentResponse.model_validate(row)


@router.delete("/{garment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_garment(
    garment_id: UUID,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> Response:
    try:
        deleted = GarmentRepository(client).delete_for_user(user_id, str(garment_id))
    except GarmentInUseError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Remove this garment from its saved outfits before deleting it.",
        ) from error
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garment not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
