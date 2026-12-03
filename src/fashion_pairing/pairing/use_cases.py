"""Application-level pairing workflows."""

from fashion_pairing.data.models import CatalogItem, ScoringConfig
from fashion_pairing.pairing.scorer import PairResult, PairScorer, rank_pairs


class PairingUseCase:
    """Rank all catalog bottoms for a selected top."""

    def __init__(self, items: list[CatalogItem], scorer: PairScorer) -> None:
        self._items = tuple(items)
        self._items_by_id = {item.item_id: item for item in items}
        self._scorer = scorer

    @classmethod
    def from_config(cls, items: list[CatalogItem], config: ScoringConfig) -> "PairingUseCase":
        return cls(items, PairScorer(config))

    def available_tops(self) -> list[CatalogItem]:
        return [item for item in self._items if item.category == "top"]

    def rank_bottoms(self, top_id: str) -> list[PairResult]:
        top = self._items_by_id.get(top_id)
        if top is None:
            raise ValueError(f"Unknown top item ID: '{top_id}'")
        if top.category != "top":
            raise ValueError(f"Item '{top_id}' is not a top")
        results = [
            self._scorer.score(top, bottom)
            for bottom in self._items
            if bottom.category == "bottom"
        ]
        return rank_pairs(results)

    def get_item(self, item_id: str) -> CatalogItem:
        """Return catalog display data for a ranked item."""
        try:
            return self._items_by_id[item_id]
        except KeyError as exc:
            raise ValueError(f"Unknown catalog item ID: '{item_id}'") from exc
