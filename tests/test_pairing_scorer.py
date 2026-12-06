"""Behavior tests for the deterministic compatibility scorer."""

import pytest

from fashion_pairing.data.models import CatalogItem, ScoringConfig
from fashion_pairing.pairing import PairScorer


@pytest.fixture
def scorer():
    config = ScoringConfig(
        weights={"color": 1.0, "pattern": 1.0, "formality": 1.0},
        minimum=0.0,
        maximum=1.0,
        missing_feature_policy="neutral_exclude_from_weighted_average",
    )
    return PairScorer(config)


def test_missing_features_are_excluded_and_lower_coverage(scorer):
    top = CatalogItem("T1", "top", "Top", "white", None, "casual", None)
    bottom = CatalogItem("B1", "bottom", "Bottom", "black", None, None, None)

    result = scorer.score(top, bottom)

    assert result.score == pytest.approx(0.9)
    assert result.coverage == pytest.approx(1 / 3)
    assert [feature.compatibility for feature in result.features] == [0.9, None, None]


def test_all_missing_metadata_uses_neutral_score(scorer):
    top = CatalogItem("T1", "top", "Top", None, None, None, None)
    bottom = CatalogItem("B1", "bottom", "Bottom", None, None, None, None)

    result = scorer.score(top, bottom)

    assert result.score == 0.5
    assert result.coverage == 0.0


def test_scorer_rejects_swapped_categories(scorer):
    bottom = CatalogItem("B1", "bottom", "Bottom", "black", "solid", "casual", None)

    with pytest.raises(ValueError, match="must have category 'top'"):
        scorer.score(bottom, bottom)
