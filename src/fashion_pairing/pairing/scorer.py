"""Weighted aggregation of individual feature compatibility rules."""

from fashion_pairing.data.models import CatalogItem, ScoringConfig
from fashion_pairing.pairing.compatibility import (
    color_compatibility,
    formality_compatibility,
    pattern_compatibility,
)
from fashion_pairing.pairing.models import PairResult


class PairScorer:
    """Combine feature compatibility values into one explainable pair score."""

    def __init__(self, config: ScoringConfig) -> None:
        if any(weight < 0 for weight in config.weights.values()):
            raise ValueError("Feature weights must be non-negative")
        self._config = config
        self._total_weight = sum(config.weights.values())
        if self._total_weight <= 0:
            raise ValueError("At least one feature weight must be greater than zero")

    def score(self, top: CatalogItem, bottom: CatalogItem) -> PairResult:
        """Return a normalized score, metadata coverage, and feature explanations."""
        if top.category != "top":
            raise ValueError(f"Item '{top.item_id}' must have category 'top'")
        if bottom.category != "bottom":
            raise ValueError(f"Item '{bottom.item_id}' must have category 'bottom'")

        features = (
            color_compatibility(top.color, bottom.color),
            pattern_compatibility(top.pattern, bottom.pattern),
            formality_compatibility(top.formality, bottom.formality),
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


def rank_pairs(results: list[PairResult]) -> list[PairResult]:
    """Sort pair scores high-to-low with stable item-ID tie breaking."""
    return sorted(results, key=lambda result: (-result.score, result.bottom_id))
