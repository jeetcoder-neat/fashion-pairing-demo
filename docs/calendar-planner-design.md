# Outfit Calendar Planner

## Product behavior

The Calendar tab plans saved outfits against a user's calendar dates. A user can browse a month, select a date, assign one saved outfit, replace that assignment, or clear it. Dates without a row are unplanned. The initial version does not create or generate outfits from the calendar.

## Data model

`calendar_days` stores one assignment per user and date:

| Column | Type | Purpose |
| --- | --- | --- |
| `user_id` | UUID | Owner; cascades when the Auth user is deleted |
| `calendar_date` | DATE | The user's calendar day, without timezone conversion |
| `outfit_id` | UUID | A saved outfit owned by the same user |
| `created_at` | TIMESTAMPTZ | First assignment time |
| `updated_at` | TIMESTAMPTZ | Most recent assignment change |

The composite primary key `(user_id, calendar_date)` enforces one outfit per user per day. A composite foreign key `(user_id, outfit_id)` to `outfits(user_id, id)` prevents cross-user assignments and cascades when an outfit is deleted. No independent calendar-day ID is needed because the owner and date identify the record. The date is stored as SQL `DATE`, not a timestamp, so a planned day cannot shift across time zones.

```mermaid
erDiagram
    AUTH_USERS ||--o{ OUTFITS : owns
    AUTH_USERS ||--o{ CALENDAR_DAYS : plans
    OUTFITS ||--o{ CALENDAR_DAYS : assigned_to
    CALENDAR_DAYS {
        uuid user_id PK
        date calendar_date PK
        uuid outfit_id FK
        timestamptz created_at
        timestamptz updated_at
    }
```

Row-level security is owner-scoped. The API still derives `user_id` from the Supabase access token; clients never submit an owner ID.

## API contract

- `GET /wardrobe/calendar?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` returns assigned dates in the inclusive range, each with its saved outfit and signed preview URL when available. Ranges are capped at 63 days for a bounded calendar query.
- `PUT /wardrobe/calendar/{calendar_date}` with `{"outfit_id":"..."}` assigns or replaces the outfit for that date. A missing or foreign-owned outfit returns 404.
- `DELETE /wardrobe/calendar/{calendar_date}` clears that date; an already-unplanned date returns 404.

## Frontend behavior

The Calendar tab renders a six-week month grid, marks today and the selected date, and shows planned outfit previews. Selecting a date opens a side panel with the day's planned outfit and a saved-outfit selector. Planning uses the idempotent `PUT`; removal uses `DELETE`. Existing swatches remain the thumbnail fallback when an outfit has no generated image.
