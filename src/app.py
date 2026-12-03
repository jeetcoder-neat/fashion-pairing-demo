"""Streamlit interface for catalog-based outfit pairing."""

from pathlib import Path

import streamlit as st

from fashion_pairing.data import CatalogRepository, DataValidationError, ScoringConfigRepository
from fashion_pairing.pairing import PairingUseCase

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = PROJECT_ROOT / "data" / "catalog.csv"
SCORING_CONFIG_PATH = PROJECT_ROOT / "config" / "scoring.json"


@st.cache_resource
def load_pairing_use_case() -> PairingUseCase:
    """Load and validate local inputs once per app process."""
    items = CatalogRepository().load(CATALOG_PATH)
    config = ScoringConfigRepository().load(SCORING_CONFIG_PATH)
    return PairingUseCase.from_config(items, config)


st.set_page_config(page_title="Fashion Pairing Demo", page_icon="👗", layout="wide")
st.title("Fashion Pairing Demo")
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
    "Scores are a transparent demo heuristic based on catalog metadata; they are not an objective "
    "measure of personal style."
)
