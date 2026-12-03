# Implementation Milestones

## M0 — Project skeleton and data contract

- Create the Python project layout and local run instructions.
- Define catalog, pair-label, scoring-config, and split-manifest formats.
- Add a small, curated sample catalog and manually labeled pairs.
- Document controlled vocabularies and label meanings.

**Done when:** sample files conform to the documented schemas and the app can load them locally.

## M1 — Data loading and validation

- Implement local catalog and label repositories.
- Validate required fields, IDs, categories, controlled values, references, and duplicate pairs.
- Keep optional attributes nullable and report actionable validation errors.

**Done when:** valid data loads into domain records; invalid data produces clear errors.

## M2 — Metadata pairing scorer

- Implement color, pattern, and formality compatibility lookup tables.
- Load equal feature weights from config.
- Implement weighted available-feature score, coverage, all-missing fallback, explanations, and deterministic tie-breaking.

**Done when:** scoring is deterministic and returns a complete PairResult for every top-bottom pair.

## M3 — Pairing use case and Streamlit flow

- Implement `rank_bottoms(top_id)` and input validation.
- Build the top selector and ranked bottom results view.
- Display scores, coverage, and feature-level explanations.

**Done when:** a user can select any valid top and inspect a ranked list of catalog bottoms.

## M4 — Evaluation

- Create and document a deterministic split manifest grouped by top.
- Implement graded NDCG@5 and aggregate across held-out tops.
- Report holdout counts and show an insufficient-data state when appropriate.
- Build the evaluation view.

**Done when:** evaluation is reproducible and no top’s pairs cross partitions. Implemented in the M4 branch; pending merge.

## M5 — Demo polish and handoff

- Add README setup and run instructions, architecture overview, data notes, and known limitations.
- Ensure errors are understandable and the demo can be run from a clean local setup.
- Capture a short walkthrough of the pairing and evaluation flows.

**Done when:** a reviewer can run the demo and understand the business goal, scoring behavior, and evaluation limits. Implemented in the M5 branch; pending merge.

## Later stretch goals

- Compare image embeddings with metadata-only scoring.
- Compare learned ranking weights with the fixed baseline after collecting more labels.
- Add trend-to-catalog matching as a separate feature.
