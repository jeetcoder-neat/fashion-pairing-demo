"""Immutable domain records loaded from local files."""

from dataclasses import dataclass
from typing import Literal

Category = Literal["top", "bottom"]
Feature = Literal["color", "pattern", "formality"]


@dataclass(frozen=True)
class CatalogItem:
    item_id: str
    category: Category
    display_name: str
    color: str | None
    pattern: str | None
    formality: str | None
    image_path: str | None


@dataclass(frozen=True)
class PairLabel:
    top_id: str
    bottom_id: str
    judgment: int


@dataclass(frozen=True)
class EvaluationSplit:
    strategy: str
    tuning_top_ids: tuple[str, ...]
    holdout_top_ids: tuple[str, ...]


@dataclass(frozen=True)
class ScoringConfig:
    weights: dict[Feature, float]
    minimum: float
    maximum: float
    missing_feature_policy: str
