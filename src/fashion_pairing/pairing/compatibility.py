"""Small, deterministic compatibility rules for individual metadata features."""

from fashion_pairing.pairing.models import FeatureResult

NEUTRAL_COLORS = {"black", "white", "navy", "beige", "brown"}
WARM_COLORS = {"red", "pink", "yellow"}
COOL_COLORS = {"blue", "green", "purple"}


def color_compatibility(top: str | None, bottom: str | None) -> FeatureResult:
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


def pattern_compatibility(top: str | None, bottom: str | None) -> FeatureResult:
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


def formality_compatibility(top: str | None, bottom: str | None) -> FeatureResult:
    if top is None or bottom is None:
        return FeatureResult(
            "formality", None, "Formality match unavailable: formality metadata is missing."
        )
    levels = {"casual": 0, "smart_casual": 1, "formal": 2}
    distance = abs(levels[top] - levels[bottom])
    value = (1.0, 0.68, 0.35)[distance]
    reason = (
        "Both items have the same formality."
        if distance == 0
        else "The items are close in formality."
        if distance == 1
        else "The items differ substantially in formality."
    )
    return FeatureResult("formality", value, reason)
