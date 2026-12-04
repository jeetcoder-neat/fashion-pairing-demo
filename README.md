# Fashion Pairing Demo

A local fashion recommendation prototype that ranks catalog bottoms for a selected top. It demonstrates product framing, explainable metadata scoring, data validation, and offline ranking evaluation.

## Run locally

Requires Python 3.11 or newer.

```bash
git clone https://github.com/jeetcoder-neat/fashion-pairing-demo.git
cd fashion-pairing-demo
python -m venv .venv
source .venv/bin/activate
pip install -e .
streamlit run src/app.py
```

On Windows PowerShell, activate the environment with `.venv\\Scripts\\Activate.ps1`.

## Demo walkthrough

1. Open **Pair outfits**, select a top, and compare the ranked bottoms.
2. Expand each result mentally through its color, pattern, and formality explanations; note compatibility and metadata coverage.
3. Open **Evaluation** to inspect mean NDCG@5, held-out top/pair counts, and per-top scores.
4. Explain that the evaluation uses a tiny synthetic dataset and illustrates the measurement flow, not market performance.

## Architecture

```text
Streamlit UI → PairingUseCase → PairScorer
      │              ↑
      └── local data repositories (CSV/JSON)
                     │
Evaluation tab → EvaluationUseCase → NDCG@5
```

The UI handles presentation; use cases coordinate workflows; repositories validate local data; the scorer is deterministic and has no UI or I/O dependency. See [LLD](docs/LLD.md) and [data contract](docs/data-contract.md).

## Data and model limitations

- Catalog items and compatibility labels are synthetic, hand-curated examples.
- Color, pattern, and formality compatibility are heuristic lookup rules with equal initial weights.
- The small holdout is grouped by top, but its scores are too noisy to generalize to shoppers or a market.
- Compatibility is subjective. A score is a ranking aid, not an objective style judgment.
- No user data, image embeddings, learned ranking model, trend feed, or cloud service is used.

See [the demo guide](docs/demo-guide.md) for a reviewer walkthrough and extension ideas.

## Project plan

The MVP implementation milestones are complete. See [milestones](docs/MILESTONES.md) for the sequence and [LLD](docs/LLD.md) for component contracts. Image embeddings and learned weights are possible later experiments after collecting more labeled data.

Current release: **0.1.0**. See [changelog](CHANGELOG.md).
