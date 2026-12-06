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
- `POST /wardrobe/garments` — generate a Gemini mannequin thumbnail and add a garment. Include `mannequin: "female"` or `"male"`; users can generate at most 2 images per UTC day. Images are stored in the private `garment-thumbnails` bucket and returned as one-day signed URLs.
- `DELETE /wardrobe/garments/{id}` — delete a garment; returns 409 while it is included in an outfit.
- `POST /wardrobe/pairings/review` — review a saved shirt and pants pair with Gemini. Body: `{"shirt_id":"...","pants_id":"..."}`. Returns the pair score/verdict/explanation plus `suggested_outfit_name` for the editable save form.
- `GET /wardrobe/outfits` — list saved outfits with their shirt and pants.
- `POST /wardrobe/outfits` — explicitly save a reviewed pair. Body: `{"shirt_id":"...","pants_id":"...","name":"Monday"}`; `name` is optional and defaults to a deterministic garment description.

Create an account with `POST /auth/signup`, then sign in with `POST /auth/login`. Both accept `{"email":"...","password":"..."}`. Login returns an access token; signup also returns a session when email confirmation is disabled. When confirmation is enabled, the email link redirects to `{FRONTEND_ORIGIN}/auth/confirmed`; add that exact URL to Supabase Auth → URL Configuration → Redirect URLs, then confirm the email and log in. Send the access token as a Bearer token to the wardrobe routes. The API never accepts a client-supplied user ID.

Example add-garment body: `{"garment_type":"shirt","color":"white","pattern":"solid","formality":"casual","mannequin":"female"}`.

## Request

```json
{
  "top": {"category": "top", "color": "white", "pattern": "solid", "formality": "casual"},
  "bottom": {"category": "bottom", "color": "blue", "pattern": "denim_wash", "formality": "casual"}
}
```

Each metadata value can be `null` if unknown. The response contains a score from 0–100, a `good`/`okay`/`poor` verdict, and a short explanation.

Set `GEMINI_MODEL` to override the default text model (`gemini-2.5-flash`) and `GEMINI_IMAGE_MODEL` to override the image model (`gemini-nano-banana-2.1`). Image prompts live in `src/fashion_pairing_api/prompts/garment_thumbnail.txt`. The per-user daily image quota is reserved atomically in Supabase; when reached, the API returns HTTP 429 with a reset-time message. Missing credentials return HTTP 503; Gemini failures return HTTP 502. Request validation errors return HTTP 422.

`POST /recommend` accepts an `item_x` with category `top` or `bottom` and returns a structured `item_y` in the opposite category, along with a short explanation. Each operation's prompt is maintained under `src/fashion_pairing_api/prompts/`.

API routes and feature-specific schemas are organized under `src/fashion_pairing_api/api/pair/` and `src/fashion_pairing_api/api/recommend/`. Shared garment metadata is in `models/items.py`.

Persistence-neutral wardrobe domain classes are in `src/fashion_pairing_api/domain/wardrobe/`. Saved outfit creation uses `GarmentValidator` and a database function to atomically persist the outfit and its garment links.

`assets/` contains licensed sample images from the earlier visual exploration; the API does not use them. See [asset credits](assets/README.md).
