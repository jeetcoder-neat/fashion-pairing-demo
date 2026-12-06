"""Validated readers for the demo's local CSV and JSON files."""

import csv
import json
from pathlib import Path
from typing import Any

from fashion_pairing.data.errors import DataValidationError
from fashion_pairing.data.models import (
    CatalogItem,
    EvaluationSplit,
    Feature,
    PairLabel,
    ScoringConfig,
)

COLORS = {
    "black", "white", "navy", "blue", "beige", "brown", "green", "red", "pink",
    "yellow", "purple", "multicolor",
}
PATTERNS = {"solid", "stripe", "plaid", "floral", "graphic", "denim_wash"}
FORMALITIES = {"casual", "smart_casual", "formal"}
FEATURES: tuple[Feature, ...] = ("color", "pattern", "formality")
EXPECTED_CATALOG_COLUMNS = {
    "item_id", "category", "display_name", "color", "pattern", "formality", "image_path"
}
EXPECTED_LABEL_COLUMNS = {"top_id", "bottom_id", "judgment"}


def _read_csv(path: Path, expected_columns: set[str]) -> list[dict[str, str | None]]:
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames is None:
                raise DataValidationError(str(path), ["file is empty or has no header row"])
            missing = expected_columns - set(reader.fieldnames)
            extra = set(reader.fieldnames) - expected_columns
            issues = []
            if missing:
                issues.append(f"missing columns: {', '.join(sorted(missing))}")
            if extra:
                issues.append(f"unexpected columns: {', '.join(sorted(extra))}")
            if issues:
                raise DataValidationError(str(path), issues)
            return list(reader)
    except FileNotFoundError as exc:
        raise DataValidationError(str(path), ["file not found"]) from exc
    except UnicodeDecodeError as exc:
        raise DataValidationError(str(path), ["file must be UTF-8 encoded"]) from exc


def _read_json(path: Path) -> Any:
    try:
        with path.open(encoding="utf-8") as stream:
            return json.load(stream)
    except FileNotFoundError as exc:
        raise DataValidationError(str(path), ["file not found"]) from exc
    except json.JSONDecodeError as exc:
        raise DataValidationError(str(path), [f"invalid JSON at line {exc.lineno}, column {exc.colno}"]) from exc
    except UnicodeDecodeError as exc:
        raise DataValidationError(str(path), ["file must be UTF-8 encoded"]) from exc


def _cell_value(row: dict[str, str | None], column: str) -> str:
    """Return a trimmed CSV cell; DictReader uses None for an omitted trailing cell."""
    return (row.get(column) or "").strip()


def _optional_value(row: dict[str, str | None], column: str) -> str | None:
    value = _cell_value(row, column)
    return value or None


class CatalogRepository:
    """Loads catalog items and validates IDs, categories, and controlled attributes."""

    def load(self, path: str | Path) -> list[CatalogItem]:
        source = Path(path)
        rows = _read_csv(source, EXPECTED_CATALOG_COLUMNS)
        issues: list[str] = []
        items: list[CatalogItem] = []
        seen_ids: set[str] = set()
        for line_number, row in enumerate(rows, start=2):
            item_id = _cell_value(row, "item_id")
            category = _cell_value(row, "category")
            name = _cell_value(row, "display_name")
            prefix = f"row {line_number}"
            if not item_id:
                issues.append(f"{prefix}: item_id is required")
            elif item_id in seen_ids:
                issues.append(f"{prefix}: duplicate item_id '{item_id}'")
            seen_ids.add(item_id)
            if category not in {"top", "bottom"}:
                issues.append(f"{prefix}: category must be 'top' or 'bottom'")
            if not name:
                issues.append(f"{prefix}: display_name is required")
            values = {feature: _optional_value(row, feature) for feature in FEATURES}
            for feature, vocabulary in (
                ("color", COLORS), ("pattern", PATTERNS), ("formality", FORMALITIES)
            ):
                value = values[feature]
                if value is not None and value not in vocabulary:
                    issues.append(f"{prefix}: unknown {feature} '{value}'")
            if item_id and category in {"top", "bottom"} and name:
                items.append(CatalogItem(
                    item_id, category, name, values["color"], values["pattern"],
                    values["formality"], _optional_value(row, "image_path")
                ))
        if issues:
            raise DataValidationError(str(source), issues)
        return items


class PairLabelRepository:
    """Loads labels and checks referential integrity against the supplied catalog."""

    def load(self, path: str | Path, items: list[CatalogItem]) -> list[PairLabel]:
        source = Path(path)
        rows = _read_csv(source, EXPECTED_LABEL_COLUMNS)
        item_by_id = {item.item_id: item for item in items}
        issues: list[str] = []
        labels: list[PairLabel] = []
        seen_pairs: set[tuple[str, str]] = set()
        for line_number, row in enumerate(rows, start=2):
            top_id, bottom_id = _cell_value(row, "top_id"), _cell_value(row, "bottom_id")
            prefix = f"row {line_number}"
            pair = (top_id, bottom_id)
            if pair in seen_pairs:
                issues.append(f"{prefix}: duplicate pair '{top_id},{bottom_id}'")
            seen_pairs.add(pair)
            top = item_by_id.get(top_id)
            bottom = item_by_id.get(bottom_id)
            if top is None:
                issues.append(f"{prefix}: unknown top_id '{top_id}'")
            elif top.category != "top":
                issues.append(f"{prefix}: item '{top_id}' is not a top")
            if bottom is None:
                issues.append(f"{prefix}: unknown bottom_id '{bottom_id}'")
            elif bottom.category != "bottom":
                issues.append(f"{prefix}: item '{bottom_id}' is not a bottom")
            try:
                judgment = int(_cell_value(row, "judgment"))
                if judgment not in {0, 1, 2}:
                    raise ValueError
            except (TypeError, ValueError):
                issues.append(f"{prefix}: judgment must be integer 0, 1, or 2")
                continue
            if top is not None and top.category == "top" and bottom is not None and bottom.category == "bottom":
                labels.append(PairLabel(top_id, bottom_id, judgment))
        if issues:
            raise DataValidationError(str(source), issues)
        return labels


class EvaluationSplitRepository:
    """Loads a disjoint split assigning each labeled top to exactly one partition."""

    def load(self, path: str | Path, labeled_top_ids: set[str]) -> EvaluationSplit:
        source = Path(path)
        raw = _read_json(source)
        issues: list[str] = []
        if not isinstance(raw, dict):
            raise DataValidationError(str(source), ["root must be a JSON object"])
        tuning = raw.get("tuning_top_ids")
        holdout = raw.get("holdout_top_ids")
        strategy = raw.get("strategy")
        if strategy != "group_by_top":
            issues.append("strategy must be 'group_by_top'")
        for name, values in (("tuning_top_ids", tuning), ("holdout_top_ids", holdout)):
            if not isinstance(values, list) or any(not isinstance(value, str) or not value for value in values):
                issues.append(f"{name} must be an array of non-empty strings")
        if issues:
            raise DataValidationError(str(source), issues)
        tuning_ids, holdout_ids = set(tuning), set(holdout)
        if len(tuning_ids) != len(tuning):
            issues.append("tuning_top_ids contains duplicates")
        if len(holdout_ids) != len(holdout):
            issues.append("holdout_top_ids contains duplicates")
        if tuning_ids & holdout_ids:
            issues.append("tuning and holdout top IDs must be disjoint")
        assigned = tuning_ids | holdout_ids
        if assigned != labeled_top_ids:
            issues.append(
                f"split IDs must match labeled tops; missing={sorted(labeled_top_ids - assigned)}, "
                f"extra={sorted(assigned - labeled_top_ids)}"
            )
        if issues:
            raise DataValidationError(str(source), issues)
        return EvaluationSplit(strategy, tuple(tuning), tuple(holdout))


class ScoringConfigRepository:
    """Loads weights and scoring conventions from JSON."""

    def load(self, path: str | Path) -> ScoringConfig:
        source = Path(path)
        raw = _read_json(source)
        if not isinstance(raw, dict):
            raise DataValidationError(str(source), ["root must be a JSON object"])
        issues: list[str] = []
        weights = raw.get("weights")
        scale = raw.get("compatibility_scale")
        policy = raw.get("missing_feature_policy")
        if not isinstance(weights, dict) or set(weights) != set(FEATURES):
            issues.append(f"weights must define exactly: {', '.join(FEATURES)}")
        else:
            for feature, value in weights.items():
                if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
                    issues.append(f"weight '{feature}' must be a non-negative number")
        if not isinstance(scale, dict):
            issues.append("compatibility_scale must be an object")
        elif scale.get("minimum") != 0 or scale.get("maximum") != 1:
            issues.append("compatibility_scale minimum and maximum must be 0 and 1")
        if policy != "neutral_exclude_from_weighted_average":
            issues.append("unsupported missing_feature_policy")
        if issues:
            raise DataValidationError(str(source), issues)
        return ScoringConfig(weights, 0.0, 1.0, policy)
