"""Ranking metrics for ordinal human judgments."""

from collections.abc import Sequence
from math import log2


def ndcg_at_k(relevances: Sequence[int], k: int = 5) -> float:
    """Compute NDCG@k from relevance grades in predicted rank order."""
    if k <= 0:
        raise ValueError("k must be greater than zero")
    if any(relevance not in {0, 1, 2} for relevance in relevances):
        raise ValueError("Relevance grades must be 0, 1, or 2")

    def dcg(values: Sequence[int]) -> float:
        return sum((2**grade - 1) / log2(rank + 2) for rank, grade in enumerate(values[:k]))

    ideal = dcg(sorted(relevances, reverse=True))
    if ideal == 0:
        return 0.0
    return dcg(relevances) / ideal
