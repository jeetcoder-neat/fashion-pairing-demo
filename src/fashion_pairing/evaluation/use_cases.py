"""Evaluation workflow for grouped top-item holdouts."""

from dataclasses import dataclass

from fashion_pairing.data.models import CatalogItem, EvaluationSplit, PairLabel
from fashion_pairing.evaluation.metrics import ndcg_at_k
from fashion_pairing.pairing.scorer import PairScorer, rank_pairs


@dataclass(frozen=True)
class TopEvaluation:
    top_id: str
    pair_count: int
    ndcg: float


@dataclass(frozen=True)
class EvaluationReport:
    metric_name: str
    k: int
    mean_ndcg: float | None
    evaluated_top_count: int
    evaluated_pair_count: int
    minimum_top_count: int
    per_top: tuple[TopEvaluation, ...]
    message: str | None = None


class EvaluationUseCase:
    """Evaluate the fixed scorer on held-out tops only."""

    def __init__(
        self,
        items: list[CatalogItem],
        labels: list[PairLabel],
        split: EvaluationSplit,
        scorer: PairScorer,
        k: int = 5,
        minimum_top_count: int = 2,
    ) -> None:
        if k <= 0 or minimum_top_count <= 0:
            raise ValueError("k and minimum_top_count must be greater than zero")
        self._items_by_id = {item.item_id: item for item in items}
        self._labels = tuple(labels)
        self._split = split
        self._scorer = scorer
        self._k = k
        self._minimum_top_count = minimum_top_count

    def evaluate(self) -> EvaluationReport:
        holdout_ids = set(self._split.holdout_top_ids)
        labels_by_top: dict[str, list[PairLabel]] = {}
        for label in self._labels:
            if label.top_id in holdout_ids:
                labels_by_top.setdefault(label.top_id, []).append(label)

        if len(labels_by_top) < self._minimum_top_count:
            return EvaluationReport(
                metric_name="NDCG",
                k=self._k,
                mean_ndcg=None,
                evaluated_top_count=len(labels_by_top),
                evaluated_pair_count=sum(map(len, labels_by_top.values())),
                minimum_top_count=self._minimum_top_count,
                per_top=(),
                message=(
                    f"Insufficient labeled data: need at least {self._minimum_top_count} "
                    f"held-out tops; found {len(labels_by_top)}."
                ),
            )

        per_top: list[TopEvaluation] = []
        for top_id in sorted(labels_by_top):
            labels = labels_by_top[top_id]
            top = self._items_by_id[top_id]
            judged_bottom_ids = {label.bottom_id for label in labels}
            results = rank_pairs([
                self._scorer.score(top, self._items_by_id[bottom_id])
                for bottom_id in judged_bottom_ids
            ])
            relevance_by_bottom = {label.bottom_id: label.judgment for label in labels}
            grades = [relevance_by_bottom[result.bottom_id] for result in results]
            per_top.append(TopEvaluation(top_id, len(labels), ndcg_at_k(grades, self._k)))

        pair_count = sum(result.pair_count for result in per_top)
        return EvaluationReport(
            metric_name="NDCG",
            k=self._k,
            mean_ndcg=sum(result.ndcg for result in per_top) / len(per_top),
            evaluated_top_count=len(per_top),
            evaluated_pair_count=pair_count,
            minimum_top_count=self._minimum_top_count,
            per_top=tuple(per_top),
        )
