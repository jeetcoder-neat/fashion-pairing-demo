"""Streamlit composition root for the local fashion pairing demo."""

from pathlib import Path

import streamlit as st

from fashion_pairing.bootstrap import build_evaluation_use_case, build_pairing_use_case
from fashion_pairing.data import DataValidationError
from fashion_pairing.evaluation import EvaluationUseCase
from fashion_pairing.pairing import PairingUseCase
from fashion_pairing.ui import render_evaluation_view, render_pairing_view

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@st.cache_resource
def load_pairing() -> PairingUseCase:
    return build_pairing_use_case(PROJECT_ROOT)


@st.cache_resource
def load_evaluation() -> EvaluationUseCase:
    return build_evaluation_use_case(PROJECT_ROOT)


st.set_page_config(page_title="Fashion Pairing Demo", page_icon="👗", layout="wide")
st.title("Fashion Pairing Demo")
pairing_tab, evaluation_tab = st.tabs(["Pair outfits", "Evaluation"])

with pairing_tab:
    try:
        render_pairing_view(load_pairing())
    except DataValidationError as error:
        st.error(str(error))
        st.stop()
    except ValueError as error:
        st.error(str(error))
        st.stop()

with evaluation_tab:
    try:
        render_evaluation_view(load_evaluation())
    except DataValidationError as error:
        st.error(str(error))
        st.stop()
