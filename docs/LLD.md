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

The endpoint reuses one Gemini SDK client created during FastAPI startup and closed during shutdown. It calls Gemini once per request. The model and key are configured with `GEMINI_MODEL` and `GEMINI_API_KEY`. No catalog, database, image processing, frontend, heuristic fallback, or user authentication is part of this local MVP.

## KISS / SRP

`app.py` creates the FastAPI app, registers feature routers, and owns the shared Gemini client lifecycle. Each feature package (`api/pair/` and `api/recommend/`) owns its route and dedicated Pydantic request/response models. Common item metadata is shared in `models/items.py`. `api/common/llm.py` handles the shared LLM dependency and maps provider/validation errors to HTTP responses. `llm.py` owns Gemini structured-output calls; `prompts/` holds versionable operation instructions. This keeps each API independently understandable while sharing common item data and provider plumbing.
