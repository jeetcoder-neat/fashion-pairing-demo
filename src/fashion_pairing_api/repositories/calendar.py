"""Supabase persistence for per-user daily outfit plans."""

import logging
from datetime import date

from postgrest.exceptions import APIError
from supabase import Client

logger = logging.getLogger(__name__)


class CalendarRepository:
    def __init__(self, client: Client):
        self._client = client

    def list_for_user(self, user_id: str, start_date: date, end_date: date) -> list[dict]:
        return self._execute(
            self._client.table("calendar_days")
            .select("calendar_date, outfit_id, created_at, updated_at")
            .eq("user_id", user_id)
            .gte("calendar_date", start_date.isoformat())
            .lte("calendar_date", end_date.isoformat())
            .order("calendar_date")
        ).data

    def assign(self, user_id: str, calendar_date: date, outfit_id: str) -> dict:
        row = self._execute(
            self._client.table("calendar_days")
            .upsert(
                {
                    "user_id": user_id,
                    "calendar_date": calendar_date.isoformat(),
                    "outfit_id": outfit_id,
                },
                on_conflict="user_id,calendar_date",
            )
            .select("calendar_date, outfit_id, created_at, updated_at")
            .single()
        ).data
        return row

    def remove(self, user_id: str, calendar_date: date) -> bool:
        response = self._execute(
            self._client.table("calendar_days")
            .delete()
            .eq("user_id", user_id)
            .eq("calendar_date", calendar_date.isoformat())
            .select("calendar_date")
        )
        return bool(response.data)

    @staticmethod
    def _execute(query):
        try:
            return query.execute()
        except APIError as error:
            logger.error("Supabase calendar request failed code=%s", error.code)
            raise
