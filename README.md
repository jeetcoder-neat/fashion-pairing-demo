# Fashion Pairing API

A small local API that uses Gemini structured output for pair judgment and complementary item recommendations, plus authenticated Supabase-backed wardrobe garment management.

## Run locally

Requires Python 3.11 or newer and a Gemini API key.

```bash
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
uvicorn fashion_pairing_api.app:app --reload --app-dir src
```

Before starting the API, add your keys to the local `.env` file. `.env` is ignored by Git; `.env.example` shows the expected variables.

For Supabase, set `SUPABASE_URL` (or `SUPABASE_PROJECT_ID`), `SUPABASE_PUBLISHABLE_KEY`, and a server-side `SUPABASE_SECRET_KEY` (`sb_secret_...`). Keep the secret key in the backend only. Apply all SQL migrations in `supabase/migrations/` to your Supabase project before using the wardrobe endpoints. Set `FRONTEND_ORIGIN` to your frontend URL when it differs from `http://localhost:5173`.

Open `http://127.0.0.1:8000/docs` to try `POST /match` and `POST /recommend`.

Wardrobe endpoints require a valid Supabase Auth access token as `Authorization: Bearer <access-token>`:

- `GET /wardrobe/garments` — list the signed-in user's garments.
- `POST /wardrobe/garments` — add garment metadata. Garment cards use the app's simple local thumbnails.
- `DELETE /wardrobe/garments/{id}` — delete a garment; returns 409 while it is included in an outfit.
- `POST /wardrobe/pairings/review` — review a saved shirt and pants pair with Gemini and generate an outfit preview with Cloudflare Workers AI on the selected standard mannequin. Body: `{"shirt_id":"...","pants_id":"...","mannequin":"female"}` (`female` or `male`). Returns the score/verdict/explanation, `suggested_outfit_name`, and a base64 `image_data` preview with its `image_mime_type`. Users can generate 5 outfit previews per UTC day; when that limit is reached, the score still returns with a user-facing `image_message`.
- `POST /wardrobe/outfits` — explicitly save a reviewed pair. Body: `{"shirt_id":"...","pants_id":"...","name":"Monday"}`; `name` is optional and defaults to a deterministic garment description.
- `GET /wardrobe/outfits` — list saved outfits with their shirt and pants.
- `DELETE /wardrobe/outfits/{id}` — delete a saved outfit.
- `GET /wardrobe/calendar?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` — list planned outfits for an inclusive date range (up to 63 days).
- `PUT /wardrobe/calendar/{calendar_date}` with `{"outfit_id":"..."}` — plan or replace the saved outfit for a user-owned calendar date.
- `DELETE /wardrobe/calendar/{calendar_date}` — clear the planned outfit for that date.
- `GET /wardrobe/ootd?date=YYYY-MM-DD&exclude_outfit_id=...` — recommend an outfit not already planned for that date. The least recently worn outfit wins, with random tie-breaking. `date` defaults to the server's current date; pass `exclude_outfit_id` to skip a suggestion.
- `POST /wardrobe/ootd/wear` with `{"outfit_id":"...","worn_date":"YYYY-MM-DD"}` — record that the outfit was worn. This explicit action is the only one that updates rotation history.

When a reviewed outfit is saved, its generated preview is copied to the private Supabase Storage bucket `outfit-previews`; `outfits.image_path` stores the user's object path. Outfit list and save responses include a short-lived signed `image_url`. Older outfits without a stored preview continue to display garment color swatches.

The Calendar tab assigns one saved outfit per user and date. Dates are stored as SQL `DATE` values (not timestamps), so the user's selected day cannot shift across time zones. The composite `(user_id, calendar_date)` primary key enforces one plan per day, while a composite foreign key restricts assignments to the same user's outfits. See [the calendar design](docs/calendar-planner-design.md) and apply its migration before using the calendar API.

OOTD uses per-outfit rotation history: unseen outfits rank first, followed by the outfits with the oldest `last_worn_date`. It excludes outfits already planned for the requested day. Skipping is transient through `exclude_outfit_id`; only the explicit wear endpoint changes history. Apply `supabase/migrations/202612100001_outfit_rotation.sql` before using these endpoints.

Create an account with `POST /auth/signup`, then sign in with `POST /auth/login`. Both accept `{"email":"...","password":"..."}`. Login returns an access token; signup also returns a session when email confirmation is disabled. When confirmation is enabled, the email link redirects to `{FRONTEND_ORIGIN}/auth/confirmed`; add that exact URL to Supabase Auth → URL Configuration → Redirect URLs, then confirm the email and log in. Send the access token as a Bearer token to the wardrobe routes. The API never accepts a client-supplied user ID.

Example add-garment body: `{"garment_type":"shirt","color":"white","pattern":"solid","formality":"casual"}`.

## Request

```json
{
  "top": {"category": "top", "color": "white", "pattern": "solid", "formality": "casual"},
  "bottom": {"category": "bottom", "color": "blue", "pattern": "denim_wash", "formality": "casual"}
}
```

Each metadata value can be `null` if unknown. The response contains a score from 0–100, a `good`/`okay`/`poor` verdict, and a short explanation.

Set `GEMINI_MODEL` to override the text review model (`gemini-2.5-flash`). Outfit previews use Cloudflare Workers AI with `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, and `CLOUDFLARE_IMAGE_MODEL` (default `@cf/black-forest-labs/flux-2-klein-4b`). Set `ENABLE_OUTFIT_IMAGE_GENERATION=false` to return the AI pairing review without making an image request; it defaults to `true`. Gemini and Cloudflare requests share the five-minute review timeout. The outfit preview prompt lives in `src/fashion_pairing_api/prompts/outfit_preview.txt`. The per-user daily image quota is reserved atomically in Supabase. Image generation failures are logged and returned as `image_message` without losing the pairing score. Missing credentials return HTTP 503; text pairing failures return HTTP 502. Request validation errors return HTTP 422.

To test the outfit image prompt locally, activate the project virtual environment and run `python scripts/test_image_prompt.py`. This calls Cloudflare Workers AI directly without going through the Fashion Pairing API. Set garment details with flags such as `--shirt-color "bright orange" --pants-color cream --mannequin male`; the generated image is saved under `generated/` by default.

`POST /recommend` accepts an `item_x` with category `top` or `bottom` and returns a structured `item_y` in the opposite category, along with a short explanation. Each operation's prompt is maintained under `src/fashion_pairing_api/prompts/`.

API routes and feature-specific schemas are organized under `src/fashion_pairing_api/api/pair/` and `src/fashion_pairing_api/api/recommend/`. Shared garment metadata is in `models/items.py`.

Persistence-neutral wardrobe domain classes are in `src/fashion_pairing_api/domain/wardrobe/`. Saved outfit creation uses `GarmentValidator` and a database function to atomically persist the outfit and its garment links.

`assets/` contains licensed sample images from the earlier visual exploration; the API does not use them. See [asset credits](assets/README.md).
