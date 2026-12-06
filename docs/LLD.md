# Fashion Pairing API: LLD

## Scope

One local FastAPI endpoint matches a metadata-described top against a metadata-described bottom using Gemini and returns a score, verdict, and explanation.

## Request and response

`POST /match` accepts `top` and `bottom` objects. Each object contains `category`, `color`, `pattern`, and `formality`; metadata may be `null`. Pydantic validates the top and bottom categories.

The response contains `score` (`0–100`), `verdict` (`good`, `okay`, or `poor`), and `explanation` (short text). FastAPI returns 422 for invalid input, 503 when `GEMINI_API_KEY` is missing, and 502 when Gemini fails or returns an invalid result.

## Flow

```text
HTTP request → Pydantic validation → Gemini structured-output request → response validation → HTTP response
```

The endpoint reuses one Gemini SDK client created during FastAPI startup and closed during shutdown. It calls Gemini once per request. The model and key are configured with `GEMINI_MODEL` and `GEMINI_API_KEY`. No catalog, database, image processing, frontend, heuristic fallback, or user authentication is part of this local MVP.

## KISS / SRP

The API module owns the single request flow and its contract. Pydantic owns input/output validation. Gemini owns the compatibility judgment. There are no provider interfaces or extra service classes while only one provider and endpoint exist.
