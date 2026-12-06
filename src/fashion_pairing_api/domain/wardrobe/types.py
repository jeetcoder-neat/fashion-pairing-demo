"""Shared wardrobe value types."""

from enum import StrEnum


class GarmentType(StrEnum):
    SHIRT = "shirt"
    PANTS = "pants"
    JACKET = "jacket"
    SHOES = "shoes"
    ACCESSORY = "accessory"
