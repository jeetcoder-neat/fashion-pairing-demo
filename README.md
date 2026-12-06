# Fashion Pairing API

A small local API that uses Gemini structured output for two metadata-based tasks: judge a top-bottom pair, or recommend a complementary item for one garment. It has no catalog, database, frontend, or fallback heuristic.

## Run locally

Requires Python 3.11 or newer and a Gemini API key.

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
uvicorn fashion_pairing_api.app:app --reload --app-dir src
```

Before starting the API, add your keys to the local `.env` file. The app loads Gemini settings on startup; Supabase values are placeholders for the planned wardrobe persistence integration. `.env` is ignored by Git; `.env.example` shows the expected variables.

For Supabase, set `SUPABASE_URL` and a server-side `SUPABASE_SECRET_KEY` (`sb_secret_...`). Keep the secret key in the backend only. The current API does not yet connect to Supabase.

Open `http://127.0.0.1:8000/docs` to try `POST /match` and `POST /recommend`.

## Request

```json
{
  "top": {"category": "top", "color": "white", "pattern": "solid", "formality": "casual"},
  "bottom": {"category": "bottom", "color": "blue", "pattern": "denim_wash", "formality": "casual"}
}
```

Each metadata value can be `null` if unknown. The response contains a score from 0–100, a `good`/`okay`/`poor` verdict, and a short explanation.

Set `GEMINI_MODEL` to override the default model (`gemini-2.5-flash`). Missing credentials return HTTP 503; Gemini or invalid model output returns HTTP 502. Request validation errors return HTTP 422.

`POST /recommend` accepts an `item_x` with category `top` or `bottom` and returns a structured `item_y` in the opposite category, along with a short explanation. Each operation's prompt is maintained under `src/fashion_pairing_api/prompts/`.

API routes and feature-specific schemas are organized under `src/fashion_pairing_api/api/pair/` and `src/fashion_pairing_api/api/recommend/`. Shared garment metadata is in `models/items.py`.

Persistence-neutral wardrobe domain classes are in `src/fashion_pairing_api/domain/wardrobe/`. `Wardrobe.add_outfit()` uses `GarmentValidator` to require at least one shirt and one pair of pants per saved outfit. These classes are groundwork only; wardrobe endpoints and database storage are not part of the current API.

`assets/` contains licensed sample images from the earlier visual exploration; the API does not use them. See [asset credits](assets/README.md).
