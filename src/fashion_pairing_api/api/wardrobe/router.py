"""Manage the authenticated user's garments and saved outfits."""

import logging
from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from google.genai import errors as genai_errors

from fashion_pairing_api.api.common.llm import get_fashion_llm, run_llm
from fashion_pairing_api.api.common.supabase import get_current_user_id, get_supabase
from fashion_pairing_api.api.wardrobe.outfits import OutfitCreate, OutfitResponse
from fashion_pairing_api.api.wardrobe.pairings import PairingReviewRequest, PairingReviewResponse
from fashion_pairing_api.api.wardrobe.schemas import GarmentCreate, GarmentResponse
from fashion_pairing_api.domain.wardrobe.models import Garment, Outfit
from fashion_pairing_api.domain.wardrobe.types import GarmentType
from fashion_pairing_api.domain.wardrobe.validators import GarmentValidator, OutfitValidationError
from fashion_pairing_api.image_generation import GarmentImageGenerator
from fashion_pairing_api.models.items import Bottom, Top
from fashion_pairing_api.repositories.garments import GarmentInUseError, GarmentRepository
from fashion_pairing_api.repositories.outfits import OutfitRepository
from supabase import Client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/wardrobe/garments", tags=["wardrobe"])
wardrobe_router = APIRouter(prefix="/wardrobe", tags=["wardrobe"])


@router.get("", response_model=list[GarmentResponse])
def list_garments(
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> list[GarmentResponse]:
    rows = GarmentRepository(client).list_for_user(user_id)
    return [_garment_response(row, client) for row in rows]


@router.post("", response_model=GarmentResponse, status_code=status.HTTP_201_CREATED)
def add_garment(
    garment: GarmentCreate,
    http_request: Request,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> GarmentResponse:
    generator: GarmentImageGenerator | None = http_request.app.state.garment_image_generator
    if generator is None:
        raise HTTPException(status_code=503, detail="Set GEMINI_API_KEY to generate garment images.")
    try:
        reservation = client.rpc("reserve_garment_image", {"p_user_id": user_id}).execute().data
    except Exception as error:
        logger.exception("Garment image quota reservation failed")
        raise HTTPException(status_code=503, detail="Image generation is temporarily unavailable.") from error
    if isinstance(reservation, list):
        reservation = reservation[0]
    if not reservation["allowed"]:
        reset = datetime.fromisoformat(reservation["resets_at"].replace("Z", "+00:00"))
        retry_after = max(1, int((reset - datetime.now(timezone.utc)).total_seconds()))
        utc_reset = reset.astimezone(timezone.utc).strftime("%-I:%M %p UTC")
        raise HTTPException(
            status_code=429,
            detail=f"You’ve reached today’s limit of 2 generated garment images. Try again after {utc_reset}.",
            headers={"Retry-After": str(retry_after)},
        )

    storage_path = f"{user_id}/{uuid4()}.png"
    image_saved = False
    try:
        preview = Garment(
            garment_id="pending", garment_type=garment.garment_type, color=garment.color,
            pattern=garment.pattern, formality=garment.formality,
        )
        image = generator.generate(preview, garment.mannequin)
        client.storage.from_("garment-thumbnails").upload(
            storage_path, image, {"content-type": "image/png"}
        )
        image_saved = True
        values = garment.model_dump(mode="json", exclude={"mannequin"})
        values.update(image_path=storage_path, mannequin=garment.mannequin)
        row = GarmentRepository(client).add_for_user(user_id, values)
        return _garment_response(row, client)
    except genai_errors.APIError as error:
        logger.error("Gemini image generation failed code=%s: %s", error.code, error.message)
        _rollback_image_creation(client, user_id, storage_path, image_saved)
        raise HTTPException(status_code=502, detail="Gemini image generation failed. Please try again.") from error
    except Exception as error:
        logger.exception("Garment image creation failed")
        _rollback_image_creation(client, user_id, storage_path, image_saved)
        raise HTTPException(status_code=502, detail="Could not create the garment image. Please try again.") from error


@router.delete("/{garment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_garment(
    garment_id: UUID,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> Response:
    image_path = GarmentRepository(client).image_path_for_user(user_id, str(garment_id))
    try:
        deleted = GarmentRepository(client).delete_for_user(user_id, str(garment_id))
    except GarmentInUseError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Remove this garment from its saved outfits before deleting it.",
        ) from error
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Garment not found.")
    if image_path:
        client.storage.from_("garment-thumbnails").remove([image_path])
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@wardrobe_router.post("/pairings/review", response_model=PairingReviewResponse)
def review_pairing(
    request: PairingReviewRequest,
    http_request: Request,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> PairingReviewResponse:
    garments = GarmentRepository(client)
    shirt = garments.get_for_user(user_id, str(request.shirt_id))
    pants = garments.get_for_user(user_id, str(request.pants_id))
    if not shirt or not pants:
        raise HTTPException(status_code=404, detail="One or more garments were not found.")
    if shirt.garment_type != GarmentType.SHIRT or pants.garment_type != GarmentType.PANTS:
        raise HTTPException(status_code=422, detail="Choose one shirt and one pair of pants.")
    llm = get_fashion_llm(http_request)
    top = Top(category="top", color=shirt.color, pattern=shirt.pattern, formality=shirt.formality)
    bottom = Bottom(
        category="bottom", color=pants.color, pattern=pants.pattern, formality=pants.formality
    )
    pairing = run_llm("match", lambda: llm.match(top, bottom))
    return PairingReviewResponse(
        **pairing.model_dump(), suggested_outfit_name=_default_outfit_name(shirt, pants)
    )


@wardrobe_router.get("/outfits", response_model=list[OutfitResponse])
def list_outfits(
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> list[OutfitResponse]:
    rows = OutfitRepository(client).list_for_user(user_id)
    return [OutfitResponse.model_validate(row) for row in rows]


@wardrobe_router.post(
    "/outfits", response_model=OutfitResponse, status_code=status.HTTP_201_CREATED
)
def save_outfit(
    outfit: OutfitCreate,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> OutfitResponse:
    garments = GarmentRepository(client)
    shirt = garments.get_for_user(user_id, str(outfit.shirt_id))
    pants = garments.get_for_user(user_id, str(outfit.pants_id))
    if not shirt or not pants:
        raise HTTPException(status_code=404, detail="One or more garments were not found.")
    if shirt.garment_type != GarmentType.SHIRT or pants.garment_type != GarmentType.PANTS:
        raise HTTPException(status_code=422, detail="Choose one shirt and one pair of pants.")
    name = (
        outfit.name.strip()
        if outfit.name and outfit.name.strip()
        else _default_outfit_name(shirt, pants)
    )
    try:
        GarmentValidator().validate(Outfit("pending", name, (shirt, pants)))
    except OutfitValidationError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    row = OutfitRepository(client).save_for_user(
        user_id, name, str(outfit.shirt_id), str(outfit.pants_id)
    )
    return OutfitResponse.model_validate(row)


@wardrobe_router.delete("/outfits/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_outfit(
    outfit_id: UUID,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> Response:
    deleted = OutfitRepository(client).delete_for_user(user_id, str(outfit_id))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outfit not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _default_outfit_name(shirt, pants) -> str:
    shirt_description = " ".join(value for value in (shirt.color, "shirt") if value)
    pants_description = " ".join(value for value in (pants.color, "pants") if value)
    return f"{shirt_description.title()} + {pants_description.title()}"


def _garment_response(garment, client: Client) -> GarmentResponse:
    image_url = (
        client.storage.from_("garment-thumbnails").create_signed_url(garment.image_path, 86400)["signedURL"]
        if garment.image_path else None
    )
    return GarmentResponse(
        garment_id=garment.garment_id, garment_type=garment.garment_type, color=garment.color,
        pattern=garment.pattern, formality=garment.formality, image_url=image_url,
        mannequin=garment.mannequin, created_at=garment.created_at,
    )


def _rollback_image_creation(client: Client, user_id: str, path: str, image_saved: bool) -> None:
    try:
        if image_saved:
            client.storage.from_("garment-thumbnails").remove([path])
        client.rpc("release_garment_image", {"p_user_id": user_id}).execute()
    except Exception:
        logger.exception("Could not roll back failed garment image creation")
