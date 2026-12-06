"""Metadata-based outfit pairing."""

from fashion_pairing.pairing.models import FeatureResult, PairResult
from fashion_pairing.pairing.scorer import PairScorer
from fashion_pairing.pairing.use_cases import PairingUseCase

__all__ = ["FeatureResult", "PairResult", "PairScorer", "PairingUseCase"]
