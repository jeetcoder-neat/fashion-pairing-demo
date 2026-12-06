# Changelog

## Unreleased

Added authenticated Supabase-backed garment list, create, and delete endpoints, plus a wardrobe schema migration with ownership policies and restricted deletion for garments referenced by outfits.

Added backend Supabase Auth signup and login endpoints that return access tokens for authenticated wardrobe calls. Added `SUPABASE_PROJECT_ID` configuration support.

Added persistence-neutral wardrobe domain models and a garment validator requiring at least one shirt and one pair of pants in every saved outfit.

## 0.4.0 — 2026-12-06

Organized pair and recommendation endpoints into separate API packages with dedicated routers and Pydantic contracts. Shared item metadata and Gemini plumbing remain centralized.

## 0.3.0 — 2026-12-06

Added `POST /recommend` to generate a complementary opposite-category item from metadata. Extracted Pydantic contracts and Gemini calls into dedicated modules and moved prompts into package data.

## 0.2.0 — 2026-12-06

Replaced the local heuristic UI with one Gemini-backed FastAPI endpoint for matching a top and bottom from metadata. See [README](README.md) for setup and request examples.

## 0.1.0 — 2026-12-04

First portfolio-demo release of Fashion Pairing Demo.

### Included

- Local Streamlit flow to select a top and rank catalog bottoms.
- Explainable metadata scoring for color, pattern, and formality.
- Feature coverage and explicit missing-metadata behavior.
- Validated local catalog, label, evaluation split, and scoring configuration files.
- Held-out-by-top evaluation using graded NDCG@5.
- Setup instructions and reviewer walkthrough.

### Limitations

- Product catalog and human judgments are synthetic examples.
- Compatibility scores are hand-set heuristics, not learned predictions.
- The small holdout is illustrative and does not estimate shopper preferences or business lift.
- The app runs locally and is not hosted.

See [README](README.md) for setup and [LLD](docs/LLD.md) for design details.
