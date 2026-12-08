"""HTTP response mapping for saved outfits."""

import logging

from fashion_pairing_api.api.wardrobe.outfits import OutfitResponse
from fashion_pairing_api.repositories.outfit_images import OutfitImageRepository

logger = logging.getLogger(__name__)


def outfit_response(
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
