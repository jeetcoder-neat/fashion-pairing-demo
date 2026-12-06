"""Result records produced by the pairing domain."""

from dataclasses import dataclass

from fashion_pairing.data.models import Feature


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
