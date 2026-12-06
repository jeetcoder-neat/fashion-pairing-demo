"""Wardrobe garment composition rules."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fashion_pairing_api.domain.wardrobe.models import Outfit

from fashion_pairing_api.domain.wardrobe.types import GarmentType


class OutfitValidationError(ValueError):
    """Raised when an outfit does not contain its required garment types."""


class GarmentValidator:
    REQUIRED_TYPES = frozenset({GarmentType.SHIRT, GarmentType.PANTS})

    def validate(self, outfit: Outfit) -> None:
        present_types = {garment.garment_type for garment in outfit.garments}
        missing = self.REQUIRED_TYPES - present_types
        if missing:
            names = ", ".join(sorted(garment_type.value for garment_type in missing))
            raise OutfitValidationError(f"Outfit requires at least one of: {names}.")
