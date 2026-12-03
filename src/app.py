"""Streamlit interface for catalog-based outfit pairing."""

from pathlib import Path

import streamlit as st

from fashion_pairing.data import (
    CatalogRepository,
    DataValidationError,
    EvaluationSplitRepository,
    PairLabelRepository,
    ScoringConfigRepository,
)
from fashion_pairing.evaluation import EvaluationUseCase
from fashion_pairing.pairing import PairingUseCase
from fashion_pairing.pairing.scorer import PairScorer

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = PROJECT_ROOT / "data" / "catalog.csv"
SCORING_CONFIG_PATH = PROJECT_ROOT / "config" / "scoring.json"
PAIR_LABELS_PATH = PROJECT_ROOT / "data" / "pair_labels.csv"
SPLIT_PATH = PROJECT_ROOT / "data" / "evaluation_split.json"


@st.cache_resource
def load_pairing_use_case() -> PairingUseCase:
    """Load and validate local inputs once per app process."""
    items = CatalogRepository().load(CATALOG_PATH)
    config = ScoringConfigRepository().load(SCORING_CONFIG_PATH)
    return PairingUseCase.from_config(items, config)


@st.cache_resource
def load_evaluation_report():
    """Load labels and compute the held-out evaluation report."""
    items = CatalogRepository().load(CATALOG_PATH)
    labels = PairLabelRepository().load(PAIR_LABELS_PATH, items)
    labeled_top_ids = {label.top_id for label in labels}
    split = EvaluationSplitRepository().load(SPLIT_PATH, labeled_top_ids)
    config = ScoringConfigRepository().load(SCORING_CONFIG_PATH)
    return EvaluationUseCase(items, labels, split, PairScorer(config)).evaluate()


st.set_page_config(page_title="Fashion Pairing Demo", page_icon="👗", layout="wide")
st.title("Fashion Pairing Demo")
pairing_tab, evaluation_tab = st.tabs(["Pair outfits", "Evaluation"])

with pairing_tab:
    st.caption("Choose a top to see metadata-based bottom recommendations.")
    try:
        pairing = load_pairing_use_case()
    except DataValidationError as error:
        st.error(str(error))
        st.stop()

    tops = pairing.available_tops()
    if not tops:
        st.warning("No top items are available in the catalog.")
        st.stop()

    selected_top = st.selectbox(
        "Choose a top",
        tops,
        format_func=lambda item: f"{item.display_name} ({item.item_id})",
    )
    st.subheader(f"Bottoms that pair with {selected_top.display_name}")

    try:
        results = pairing.rank_bottoms(selected_top.item_id)
    except ValueError as error:
        st.error(str(error))
        st.stop()

    if not results:
        st.info("No bottoms are available in the catalog.")
    else:
        for rank, result in enumerate(results, start=1):
            bottom = pairing.get_item(result.bottom_id)
            with st.container(border=True):
                left, right = st.columns([3, 1])
                with left:
                    st.markdown(f"### {rank}. {bottom.display_name}")
                    st.caption(f"Item ID: {bottom.item_id}")
                with right:
                    st.metric("Compatibility", f"{result.score:.0%}")
                    st.caption(f"Metadata coverage: {result.coverage:.0%}")
                for feature in result.features:
                    if feature.compatibility is None:
                        st.write(f"**{feature.name.title()}:** Not available — {feature.explanation}")
                    else:
                        st.write(
                            f"**{feature.name.title()}:** {feature.compatibility:.0%} — "
                            f"{feature.explanation}"
                        )

    st.caption(
        "Scores are a transparent demo heuristic based on catalog metadata; they are not an "
        "objective measure of personal style."
    )

with evaluation_tab:
    st.caption("Offline ranking quality on held-out tops with human-labeled item pairs.")
    try:
        report = load_evaluation_report()
    except DataValidationError as error:
        st.error(str(error))
        st.stop()

    if report.message:
        st.warning(report.message)
    else:
        first, second, third = st.columns(3)
        first.metric(f"Mean {report.metric_name}@{report.k}", f"{report.mean_ndcg:.3f}")
        second.metric("Held-out tops", report.evaluated_top_count)
        third.metric("Labeled pairs", report.evaluated_pair_count)
        st.dataframe(
            [
                {"Top ID": item.top_id, "Labeled pairs": item.pair_count,
                 f"NDCG@{report.k}": round(item.ndcg, 3)}
                for item in report.per_top
            ],
            use_container_width=True,
            hide_index=True,
        )
    st.caption(
        "The holdout is grouped by top item. This small synthetic dataset is for demonstrating "
        "evaluation flow and does not estimate real-world preference quality."
    )
