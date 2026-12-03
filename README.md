# Fashion Pairing Demo

A local demo that ranks catalog bottoms for a selected top using transparent item metadata. The MVP uses hand-set compatibility weights and human-labeled pairs for evaluation.

## Project status

Milestones 0–4 establish the project, validated data readers, metadata scorer, local pairing flow, and held-out evaluation view. See [the LLD](docs/LLD.md) and [implementation milestones](docs/MILESTONES.md).

## Run

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
streamlit run src/app.py
```

The local app lets you select a top and inspect ranked bottoms with score factors and metadata coverage.

## Data

- `data/catalog.csv`: demo tops and bottoms with controlled metadata.
- `data/pair_labels.csv`: human-style ordinal judgments (`0` poor, `1` acceptable, `2` works well).
- `data/evaluation_split.json`: deterministic split grouped by top; holdout tops are not for tuning.
- `config/scoring.json`: initial equal weights and compatibility value conventions.

See [data contract](docs/data-contract.md). Sample records are synthetic and intended only for this demo.

## Scope

The MVP is a local Streamlit app for item-to-item pairing. Image embeddings, learned weights, personalization, and trend analysis are stretch goals or out of scope.
