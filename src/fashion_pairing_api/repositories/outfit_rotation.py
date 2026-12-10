"""Persistence for the last date each saved outfit was worn."""

from datetime import date

from supabase import Client


class OutfitRotationRepository:
    def __init__(self, client: Client):
        self._client = client

    def last_worn_dates(self, user_id: str) -> dict[str, date]:
        response = (
            self._client.table("outfit_rotation")
            .select("outfit_id, last_worn_date")
            .eq("user_id", user_id)
            .execute()
        )
        return {
            str(row["outfit_id"]): date.fromisoformat(row["last_worn_date"])
            for row in response.data
        }

    def mark_worn(self, user_id: str, outfit_id: str, worn_date: date) -> None:
        (
            self._client.table("outfit_rotation")
            .upsert(
                {
                    "user_id": user_id,
                    "outfit_id": outfit_id,
                    "last_worn_date": worn_date.isoformat(),
                },
                on_conflict="user_id,outfit_id",
            )
            .execute()
        )
