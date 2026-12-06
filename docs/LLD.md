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

`app.py` owns routing, HTTP errors, and the Gemini client lifecycle. `schemas.py` defines both request and response contracts. `llm.py` owns the two Gemini calls and shared structured-output configuration. `prompts/match.txt` and `prompts/recommend.txt` hold versionable operation-specific instructions. No provider interfaces or extra abstraction layers are needed for one provider.
