"""Environment-backed application settings."""

import os

GEMINI_TIMEOUT_SECONDS = 300
DAILY_IMAGE_GENERATION_LIMIT = 5


def outfit_image_generation_enabled() -> bool:
    return os.getenv("ENABLE_OUTFIT_IMAGE_GENERATION", "true").strip().lower() in {
        "true", "1", "yes", "on"
    }


def supabase_url() -> str | None:
    url = os.getenv("SUPABASE_URL")
    project_id = os.getenv("SUPABASE_PROJECT_ID")
    return url or (f"https://{project_id}.supabase.co" if project_id else None)
