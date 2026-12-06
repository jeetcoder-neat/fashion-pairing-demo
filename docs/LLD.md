# Fashion Pairing API: LLD

## Scope

Two local FastAPI endpoints use Gemini structured output over item metadata: `/match` judges a supplied top-bottom pair; `/recommend` generates one complementary garment in the opposite category.

## Request and response

`POST /match` accepts `top` and `bottom` objects. Each object contains `category`, `color`, `pattern`, and `formality`; metadata may be `null`. Pydantic validates the top and bottom categories.

The response contains `score` (`0–100`), `verdict` (`good`, `okay`, or `poor`), and `explanation` (short text). FastAPI returns 422 for invalid input, 503 when `GEMINI_API_KEY` is missing, and 502 when Gemini fails or returns an invalid result.

`POST /recommend` accepts `item_x` with category `top` or `bottom`. Its response contains `item_y` (`category`, `color`, `pattern`, `formality`) and a short `explanation`. The API rejects a generated item in the same category with HTTP 502.

## Flow

```text
HTTP request → Pydantic validation → operation-specific LLM method and prompt → Gemini structured output → response validation → HTTP response
```

The app reuses one Gemini SDK client created during FastAPI startup and closed during shutdown. The model and key are configured with `GEMINI_MODEL` and `GEMINI_API_KEY`.

## KISS / SRP

`app.py` creates the FastAPI app, registers feature routers, and owns the shared Gemini client lifecycle. Each feature package (`api/pair/` and `api/recommend/`) owns its route and dedicated Pydantic request/response models. Common item metadata is shared in `models/items.py`. `api/common/llm.py` handles the shared LLM dependency and maps provider/validation errors to HTTP responses. `llm.py` owns Gemini structured-output calls; `prompts/` holds versionable operation instructions. This keeps each API independently understandable while sharing common item data and provider plumbing.

## Wardrobe domain model

Wardrobe entities are persistence-neutral dataclasses, separate from both HTTP Pydantic schemas and Gemini response schemas:

- `Garment`: one user-owned clothing item, with an ID, a `GarmentType`, and optional color, pattern, and formality.
- `Outfit`: a named collection of garments. Garments are values on the domain object; a database adapter can persist them through IDs and a join table later.
- `Wardrobe`: a user-scoped collection of saved outfits. `add_outfit` validates before storing and prevents duplicate outfit IDs. Multiple outfits may reuse garments.
- `GarmentValidator`: enforces the outfit rule: every saved outfit must include at least one `shirt` and one `pants`. Extra garment types such as shoes, jackets, and accessories are allowed.
- `OutfitValidationError`: a domain validation error when required garment types are missing.

```mermaid
classDiagram
    class Wardrobe {
      +user_id
      +outfits
      +add_outfit(outfit)
    }
    class Outfit {
      +outfit_id
      +name
      +garments
    }
    class Garment {
      +garment_id
      +garment_type
      +color
      +pattern
      +formality
    }
    class GarmentValidator {
      +validate(outfit)
    }
    Wardrobe "1" o-- "0..*" Outfit
    Outfit "1" *-- "2..*" Garment
    Wardrobe ..> GarmentValidator : validates before add
```

## Supabase wardrobe storage and API

`supabase/migrations/202612060001_wardrobe.sql` creates three tables: `garments`, `outfits`, and the many-to-many join table `outfit_garments`. `user_id` references Supabase Auth's `auth.users`; the app does not store passwords or duplicate login records. Composite foreign keys ensure an outfit can only contain a garment owned by the same user. Deleting an outfit cascades to its join rows; deleting a referenced garment is restricted by the database.

`GET /wardrobe/garments`, `POST /wardrobe/garments`, and `DELETE /wardrobe/garments/{id}` provide list, add, and delete operations. `POST /wardrobe/pairings/review` accepts saved `shirt_id` and `pants_id`, verifies ownership and types, maps garment metadata to pair API top/bottom metadata, and returns `PairResponse` fields plus a deterministic `suggested_outfit_name` for the UI to prefill. `GET /wardrobe/outfits` lists each saved outfit with its shirt and pants. `POST /wardrobe/outfits` explicitly saves a pair with an optional user name; if blank, the API derives a stable name from garment colors and types. Every route requires a Supabase Auth access token. `get_current_user_id` validates the token with Supabase Auth, and repositories scope every query by that verified user ID. A garment in use returns HTTP 409; an unknown or other user's garment returns 404.

Row Level Security is enabled for all three tables. The backend uses the Supabase secret key, which bypasses RLS, so ownership filtering is also enforced in the repository. Never trust a client-supplied `user_id`. Outfit composition is validated by `GarmentValidator`; a saved outfit needs a shirt and pants. `202612060002_save_outfit_rpc.sql` adds a default-invoker database function that validates garment ownership/types and inserts the outfit and links in one transaction. Execute permission is restricted to `service_role`.

## Signup and login

`POST /auth/signup` and `POST /auth/login` accept email and password and delegate identity management to Supabase Auth through the publishable key. Signup sends `email_redirect_to={FRONTEND_ORIGIN}/auth/confirmed`, where `FRONTEND_ORIGIN` defaults to `http://localhost:5173`; add that URL to Supabase's allowed redirect URLs. The confirmation page should direct the user to log in. If email confirmation is enabled, signup returns `email_confirmation_required=true` without a session. Wardrobe routes verify access tokens with Supabase Auth before deriving ownership. Passwords are forwarded to Supabase Auth and are never stored by this service. `SUPABASE_PROJECT_ID` can be used to derive the project URL when `SUPABASE_URL` is absent.
