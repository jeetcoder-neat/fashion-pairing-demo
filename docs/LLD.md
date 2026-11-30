# Fashion Pairing Demo: Low-Level Design

## Scope

A local Streamlit app lets a user select one top and ranks every valid catalog bottom using metadata: color compatibility, pattern compatibility, and formality match. It displays scores, feature coverage, and explanations. A separate evaluation view reports NDCG@5 against human-labeled pairs, with all pairs for a top assigned to the same partition.

Out of scope: personalization, image embeddings, learned weights, trend analysis, and hosting.

## Components

```text
Streamlit UI
  ├── PairingUseCase
  │     ├── CatalogRepository
  │     └── PairScorer
  └── EvaluationUseCase
        ├── PairLabelRepository
        └── RankingMetrics
```

The UI contains no scoring or metric logic. Use cases coordinate work. Repositories load and validate local files. The scorer is deterministic and independent of Streamlit and file formats. Keep modules and functions small; add interfaces only at boundaries likely to change, such as repositories and scorers.

## Data contracts

Catalog item:

```text
item_id: string                 # required, unique
category: "top" | "bottom"     # required
display_name: string            # required
color: string | null
pattern: string | null
formality: string | null
image_path: string | null       # display only; not used for scoring
```

Color, pattern, and formality values use documented controlled vocabularies. Missing attributes are valid.

Labeled pair:

```text
top_id: string
bottom_id: string
judgment: 0 | 1 | 2            # poor | acceptable | works well
```

References must resolve to the corresponding item categories. Duplicate `(top_id, bottom_id)` records are invalid.

Pair result contains `top_id`, `bottom_id`, normalized `score` (0–1), `coverage` (0–1), and feature results. Each feature result contains its name, compatibility value or unavailable status, and a short explanation.

## Scoring

Each feature returns a compatibility value in `[0, 1]` via documented lookup tables. Weights live in configuration, initially equal:

```text
color: 1
pattern: 1
formality: 1
```

For available features:

```text
score = sum(weight * compatibility) / sum(available weights)
coverage = sum(available weights) / sum(all weights)
```

If all features are missing, return score `0.5`, coverage `0`, and “Insufficient metadata.” Missing features are neutral: no reward or penalty. Sort by descending score, then ascending `bottom_id` for deterministic ties.

## Use cases

`rank_bottoms(top_id: str) -> list[PairResult]`: load selected top and all valid bottoms, score and sort. Reject unknown IDs or an item that is not a top.

`evaluate() -> EvaluationReport`: load labels, apply the checked-in top-level split, rank each held-out top’s labeled bottoms, and calculate NDCG@5. Include metric value, held-out top and pair counts, and split details.

## Evaluation

Assign tops deterministically using a checked-in split manifest; all pairs for one top remain in one partition. Holdout tops must not be used to tune weights or compatibility tables. For each held-out top, calculate NDCG@5 using judgments as graded relevance (`0`, `1`, `2`), then report the mean across tops. Show counts and split details. If the holdout is too small for a meaningful report, show “Insufficient labeled data.”

## Files and app behavior

```text
data/catalog.csv
data/pair_labels.csv
data/evaluation_split.json
config/scoring.json
src/data/
src/pairing/
src/evaluation/
src/app.py
```

Streamlit views: **Pair outfits** (select top; view ranked bottoms, score, coverage, explanations) and **Evaluation** (NDCG@5, dataset and split counts).

Validate files at startup. Show actionable errors for missing files, malformed records, duplicate IDs or pairs, invalid categories, and unknown controlled values. Missing optional attributes remain valid and are shown as unavailable in explanations.

## Extension seams

An embedding-based scorer can later implement the same result contract. Learned weights can be compared against the fixed baseline. Trend analysis remains a separate future feature.
