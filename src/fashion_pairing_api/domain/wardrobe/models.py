"""Persistence-neutral wardrobe entities."""

from dataclasses import dataclass
from datetime import datetime

from fashion_pairing_api.domain.wardrobe.types import GarmentType
from fashion_pairing_api.domain.wardrobe.validators import GarmentValidator


@dataclass(frozen=True)
class Garment:
    garment_id: str
    garment_type: GarmentType
    color: str | None = None
    pattern: str | None = None
    formality: str | None = None
    image_path: str | None = None
    mannequin: str | None = None
    created_at: datetime | None = None

    def __post_init__(self):
        if not self.garment_id.strip():
            raise ValueError("garment_id must not be empty")
        if not isinstance(self.garment_type, GarmentType):
            raise TypeError("garment_type must be a GarmentType")


@dataclass(frozen=True)
class Outfit:
    outfit_id: str
    name: str
    garments: tuple[Garment, ...]

    def __post_init__(self):
        if not self.outfit_id.strip() or not self.name.strip():
            raise ValueError("outfit_id and name must not be empty")
        object.__setattr__(self, "garments", tuple(self.garments))
        if any(not isinstance(garment, Garment) for garment in self.garments):
            raise TypeError("garments must contain Garment objects")


class Wardrobe:
    """An in-memory collection of a user's saved outfits."""

    def __init__(self, user_id: str, validator: GarmentValidator | None = None):
        if not user_id.strip():
            raise ValueError("user_id must not be empty")
        self.user_id = user_id
        self._validator = validator or GarmentValidator()
        self._outfits: dict[str, Outfit] = {}

    @property
    def outfits(self) -> tuple[Outfit, ...]:
        return tuple(self._outfits.values())

    def add_outfit(self, outfit: Outfit) -> None:
        self._validator.validate(outfit)
        if outfit.outfit_id in self._outfits:
            raise ValueError(f"Outfit already exists: {outfit.outfit_id}")
        self._outfits[outfit.outfit_id] = outfit
