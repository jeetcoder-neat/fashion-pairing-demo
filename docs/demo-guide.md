# Demo and Reviewer Guide

## Problem framing

Shoppers often evaluate products one at a time, even though outfit decisions depend on how items work together. This prototype demonstrates one narrow workflow: given a catalog top, rank available bottoms and show evidence for each ranking.

## Suggested walkthrough

1. Start the app locally and describe the scope: tops ranked against bottoms from a small catalog.
2. Select multiple tops to show that the recommendation order responds to item metadata.
3. Point out the three compatibility factors and coverage. Missing data is neutral and lowers coverage rather than acting as a mismatch.
4. Open Evaluation and explain the held-out-by-top split and graded NDCG@5.
5. State the limitation clearly: labels and products are synthetic, and no business lift has been measured.

## What this demonstrates

- Product scope selection: a testable catalog-first flow.
- AI/ML judgment: transparent deterministic baseline before image embeddings or learned weights.
- System design: isolated UI, use-case, repository, scorer, and metric responsibilities.
- Evaluation discipline: group-level holdout, graded ranking metric, sample counts, and explicit limits.

## Next experiments

- Collect independent human judgments and quantify annotator agreement.
- Compare fixed rules with learned ranking weights using a larger grouped dataset.
- Add image embeddings as a separate signal and measure whether they improve ranking quality.
- Test business outcomes with a real retailer experiment before claiming conversion impact.
