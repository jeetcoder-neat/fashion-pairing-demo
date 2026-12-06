"""Composition helpers that wire local data to application use cases."""

from pathlib import Path

from fashion_pairing.data import (
    CatalogRepository,
    EvaluationSplitRepository,
    PairLabelRepository,
    ScoringConfigRepository,
)
from fashion_pairing.evaluation import EvaluationUseCase
from fashion_pairing.pairing import PairingUseCase, PairScorer


def build_pairing_use_case(project_root: Path) -> PairingUseCase:
    """Load the catalog and scoring config required by the pairing flow."""
    items = CatalogRepository().load(project_root / "data" / "catalog.csv")
    config = ScoringConfigRepository().load(project_root / "config" / "scoring.json")
    return PairingUseCase(items, PairScorer(config))


def build_evaluation_use_case(project_root: Path) -> EvaluationUseCase:
    """Load labels and split needed by the offline evaluation flow."""
    items = CatalogRepository().load(project_root / "data" / "catalog.csv")
    labels = PairLabelRepository().load(project_root / "data" / "pair_labels.csv", items)
    labeled_top_ids = {label.top_id for label in labels}
    split = EvaluationSplitRepository().load(
        project_root / "data" / "evaluation_split.json", labeled_top_ids
    )
    config = ScoringConfigRepository().load(project_root / "config" / "scoring.json")
    return EvaluationUseCase(items, labels, split, PairScorer(config))
