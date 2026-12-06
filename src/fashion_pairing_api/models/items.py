"""Request and response contracts for the API."""

from typing import Literal

from pydantic import BaseModel


class ItemMetadata(BaseModel):
    category: Literal["top", "bottom"]
    color: str | None
    pattern: str | None
    formality: str | None


class Top(ItemMetadata):
    category: Literal["top"]


class Bottom(ItemMetadata):
    category: Literal["bottom"]


