"""Deterministic, explainable scoring for top-bottom catalog pairs."""

from dataclasses import dataclass
from fashion_pairing.data.models import CatalogItem, Feature, ScoringConfig

NEUTRAL_COLORS = {"black", "white", "navy", "beige", "brown"}
WARM_COLORS = {"red", "pink", "yellow"}
COOL_COLORS = {"blue", "green", "purple"}


@dataclass(frozen=True)
class FeatureResult:
    name: Feature
    compatibility: float | None
    explanation: str


@dataclass(frozen=True)
class PairResult:
    top_id: str
    bottom_id: str
    score: float
    coverage: float
    features: tuple[FeatureResult, ...]


class PairScorer:
    """Score pairs from curated metadata; no I/O or UI dependencies."""

    def __init__(self, config: ScoringConfig) -> None:
        if any(weight < 0 for weight in config.weights.values()):
            raise ValueError("Feature weights must be non-negative")
        self._config = config
        self._total_weight = sum(config.weights.values())
        if self._total_weight <= 0:
            raise ValueError("At least one feature weight must be greater than zero")

    def score(self, top: CatalogItem, bottom: CatalogItem) -> PairResult:
        """Return a normalized score, coverage, and feature-grounded explanations."""
        if top.category != "top":
            raise ValueError(f"Item '{top.item_id}' must have category 'top'")
        if bottom.category != "bottom":
            raise ValueError(f"Item '{bottom.item_id}' must have category 'bottom'")

        features = (
            self._color_result(top.color, bottom.color),
            self._pattern_result(top.pattern, bottom.pattern),
            self._formality_result(top.formality, bottom.formality),
        )
        available = [
            (result, self._config.weights[result.name])
            for result in features
            if result.compatibility is not None and self._config.weights[result.name] > 0
        ]
        available_weight = sum(weight for _, weight in available)
        if available_weight == 0:
            score = 0.5
        else:
            score = sum(
                float(result.compatibility) * weight for result, weight in available
            ) / available_weight
        return PairResult(
            top_id=top.item_id,
            bottom_id=bottom.item_id,
            score=min(self._config.maximum, max(self._config.minimum, score)),
            coverage=available_weight / self._total_weight,
            features=features,
        )

    @staticmethod
    def _color_result(top: str | None, bottom: str | None) -> FeatureResult:
        if top is None or bottom is None:
            return FeatureResult("color", None, "Color compatibility unavailable: color metadata is missing.")
        if top == bottom:
            value, reason = 0.82, "Matching colors create a coordinated palette."
        elif top in NEUTRAL_COLORS or bottom in NEUTRAL_COLORS:
            value, reason = 0.9, "A neutral color pairs easily with the other item's color."
        elif (top in WARM_COLORS and bottom in COOL_COLORS) or (
            top in COOL_COLORS and bottom in WARM_COLORS
        ):
            value, reason = 0.72, "Warm and cool colors create a deliberate contrast."
        else:
            value, reason = 0.58, "The colors share a broad palette family."
        return FeatureResult("color", value, reason)

    @staticmethod
    def _pattern_result(top: str | None, bottom: str | None) -> FeatureResult:
        if top is None or bottom is None:
            return FeatureResult("pattern", None, "Pattern compatibility unavailable: pattern metadata is missing.")
        if top == "solid" and bottom == "solid":
            value, reason = 0.82, "Both items have a clean, solid finish."
        elif top == "solid" or bottom == "solid":
            value, reason = 0.92, "A solid item balances the patterned or textured item."
        elif top == bottom:
            value, reason = 0.48, "Repeating the same pattern may make the outfit visually busy."
        else:
            value, reason = 0.62, "The different patterns add visual variety; check scale when styling."
        return FeatureResult("pattern", value, reason)

    @staticmethod
    def _formality_result(top: str | None, bottom: str | None) -> FeatureResult:
        if top is None or bottom is None:
            return FeatureResult("formality", None, "Formality match unavailable: formality metadata is missing.")
        levels = {"casual": 0, "smart_casual": 1, "formal": 2}
        distance = abs(levels[top] - levels[bottom])
        values = (1.0, 0.68, 0.35)
        value = values[distance]
        reason = (
            "Both items have the same formality."
            if distance == 0
            else "The items are close in formality."
            if distance == 1
            else "The items differ substantially in formality."
        )
        return FeatureResult("formality", value, reason)


def rank_pairs(results: list[PairResult]) -> list[PairResult]:
    """Sort pair scores high-to-low with stable item-ID tie breaking."""
    return sorted(results, key=lambda result: (-result.score, result.bottom_id))
