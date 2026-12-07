"""Manage the authenticated user's garments and saved outfits."""

import logging
from datetime import datetime, timezone
from time import monotonic
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from fashion_pairing_api.api.common.llm import get_fashion_llm, run_llm
from fashion_pairing_api.api.common.supabase import get_current_user_id, get_supabase
from fashion_pairing_api.api.wardrobe.outfits import OutfitCreate, OutfitResponse
from fashion_pairing_api.api.wardrobe.pairings import PairingReviewRequest, PairingReviewResponse
from fashion_pairing_api.api.wardrobe.schemas import GarmentCreate, GarmentResponse
from fashion_pairing_api.domain.wardrobe.models import Outfit
from fashion_pairing_api.domain.wardrobe.types import GarmentType
from fashion_pairing_api.domain.wardrobe.validators import GarmentValidator, OutfitValidationError
from fashion_pairing_api.image_generation import CloudflareOutfitImageGenerator
from fashion_pairing_api.models.items import Bottom, Top
from fashion_pairing_api.repositories.garments import GarmentInUseError, GarmentRepository
from fashion_pairing_api.repositories.outfit_images import OutfitImageRepository
from fashion_pairing_api.repositories.outfits import OutfitRepository
from fashion_pairing_api.settings import DAILY_IMAGE_GENERATION_LIMIT, GEMINI_TIMEOUT_SECONDS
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
    deadline = monotonic() + GEMINI_TIMEOUT_SECONDS
    request_id = http_request.state.request_id
    pairing = run_llm("match", lambda: llm.match(top, bottom, request_id), request_id)
    result = PairingReviewResponse(
        **pairing.model_dump(), suggested_outfit_name=_default_outfit_name(shirt, pants)
    )
    generator: CloudflareOutfitImageGenerator | None = (
        http_request.app.state.outfit_image_generator
    )
    if generator is None:
        result.image_message = (
            "Image generation is disabled."
            if not http_request.app.state.outfit_image_generation_enabled
            else "The pairing is ready, but image generation is unavailable."
        )
        return result

    remaining_seconds = deadline - monotonic()
    if remaining_seconds <= 0:
        result.image_message = "The pairing is ready, but the five-minute review limit was reached."
        return result

    try:
        reservation = client.rpc("reserve_garment_image", {"p_user_id": user_id}).execute().data
        if isinstance(reservation, list):
            reservation = reservation[0]
    except Exception:
        logger.exception("Outfit image quota reservation failed")
        result.image_message = "The pairing is ready, but its image limit could not be checked."
        return result

    if not reservation["allowed"]:
        reset = datetime.fromisoformat(reservation["resets_at"].replace("Z", "+00:00"))
        utc_reset = reset.astimezone(timezone.utc).strftime("%-I:%M %p UTC")
        result.image_message = (
            f"Today's limit of {DAILY_IMAGE_GENERATION_LIMIT} outfit images is used. "
            f"Image generation resets at {utc_reset}."
        )
        return result

    remaining_seconds = deadline - monotonic()
    if remaining_seconds <= 0:
        _release_image_quota(client, user_id)
        result.image_message = "The pairing is ready, but the five-minute review limit was reached."
        return result

    try:
        image = generator.generate(
            shirt, pants, request.mannequin, timeout_seconds=remaining_seconds,
            request_id=request_id,
        )
        result.image_data = image.data
        result.image_mime_type = image.mime_type
    except Exception:
        logger.exception("Outfit image generation failed")
        _release_image_quota(client, user_id)
        result.image_message = "The pairing is ready, but its image couldn't be created."
    return result


@wardrobe_router.get("/outfits", response_model=list[OutfitResponse])
def list_outfits(
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> list[OutfitResponse]:
    rows = OutfitRepository(client).list_for_user(user_id)
    images = OutfitImageRepository(client)
    return [_outfit_response(row, images) for row in rows]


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
    images = OutfitImageRepository(client)
    image_bytes = None
    if outfit.image_data is not None and outfit.image_mime_type is not None:
        try:
            image_bytes = images.decode_image(outfit.image_data, outfit.image_mime_type)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error

    repository = OutfitRepository(client)
    row = repository.save_for_user(
        user_id, name, str(outfit.shirt_id), str(outfit.pants_id)
    )
    image_message = None
    uploaded_path = None
    if image_bytes is not None and outfit.image_mime_type is not None:
        try:
            uploaded_path = images.save_for_user(
                user_id, str(row["id"]), image_bytes, outfit.image_mime_type
            )
            repository.set_image_path(user_id, str(row["id"]), uploaded_path)
            row = next(
                item for item in repository.list_for_user(user_id)
                if str(item["id"]) == str(row["id"])
            )
        except Exception:
            logger.exception("Could not persist saved outfit preview")
            if uploaded_path:
                try:
                    images.delete(uploaded_path)
                except Exception:
                    logger.exception("Could not clean up unlinked outfit preview")
            image_message = "Outfit saved, but its preview couldn't be stored."
    return _outfit_response(row, images, image_message)


@wardrobe_router.delete("/outfits/{outfit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_outfit(
    outfit_id: UUID,
    user_id: Annotated[str, Depends(get_current_user_id)],
    client: Annotated[Client, Depends(get_supabase)],
) -> Response:
    repository = OutfitRepository(client)
    image_path = repository.image_path_for_user(user_id, str(outfit_id))
    deleted = repository.delete_for_user(user_id, str(outfit_id))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outfit not found.")
    if image_path:
        try:
            OutfitImageRepository(client).delete(image_path)
        except Exception:
            logger.exception("Could not delete removed outfit preview")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _default_outfit_name(shirt, pants) -> str:
    shirt_description = " ".join(value for value in (shirt.color, "shirt") if value)
    pants_description = " ".join(value for value in (pants.color, "pants") if value)
    return f"{shirt_description.title()} + {pants_description.title()}"


def _outfit_response(
    row: dict, images: OutfitImageRepository, image_message: str | None = None
) -> OutfitResponse:
    image_url = None
    if row.get("image_path"):
        try:
            image_url = images.signed_url(row["image_path"])
        except Exception:
            logger.exception("Could not create saved outfit preview URL")
            image_message = image_message or "Outfit saved, but its preview couldn't be loaded."
    return OutfitResponse.model_validate(
        {**row, "image_url": image_url, "image_message": image_message}
    )


def _release_image_quota(client: Client, user_id: str) -> None:
    try:
        client.rpc("release_garment_image", {"p_user_id": user_id}).execute()
    except Exception:
        logger.exception("Could not release failed outfit image quota reservation")
