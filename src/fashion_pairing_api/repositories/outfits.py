"""Supabase persistence for saved outfits."""

import logging
from datetime import datetime

from postgrest.exceptions import APIError

from fashion_pairing_api.domain.wardrobe.models import Garment
from fashion_pairing_api.domain.wardrobe.types import GarmentType
from supabase import Client

logger = logging.getLogger(__name__)
GARMENT_FIELDS = "id, garment_type, color, pattern, formality, created_at"


class OutfitRepository:
    def __init__(self, client: Client):
        self._client = client

    def list_for_user(self, user_id: str) -> list[dict]:
        outfits = self._execute(
            self._client.table("outfits")
            .select("id, name, created_at, image_path")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
        ).data
        if not outfits:
            return []
        links = self._execute(
            self._client.table("outfit_garments")
            .select(f"outfit_id, garments({GARMENT_FIELDS})")
            .eq("user_id", user_id)
            .in_("outfit_id", [row["id"] for row in outfits])
        ).data
        garments_by_outfit: dict[str, list[Garment]] = {row["id"]: [] for row in outfits}
        for link in links:
            garment = link.get("garments")
            if garment:
                garments_by_outfit[link["outfit_id"]].append(self._to_domain(garment))
        results = []
        for outfit in outfits:
            garments = garments_by_outfit[outfit["id"]]
            result = {**outfit}
            result["shirt"] = next(g for g in garments if g.garment_type == GarmentType.SHIRT)
            result["pants"] = next(g for g in garments if g.garment_type == GarmentType.PANTS)
            results.append(result)
        return results

    def save_for_user(self, user_id: str, name: str, shirt_id: str, pants_id: str) -> dict:
        response = self._execute(
            self._client.rpc(
                "save_outfit_with_garments",
                {
                    "p_user_id": user_id,
                    "p_name": name,
                    "p_shirt_id": shirt_id,
                    "p_pants_id": pants_id,
                },
            )
        )
        outfit_id = response.data
        return next(row for row in self.list_for_user(user_id) if str(row["id"]) == str(outfit_id))

    def delete_for_user(self, user_id: str, outfit_id: str) -> bool:
        response = self._execute(
            self._client.table("outfits")
            .delete()
            .eq("user_id", user_id)
            .eq("id", outfit_id)
            .select("id")
        )
        return bool(response.data)

    def set_image_path(self, user_id: str, outfit_id: str, image_path: str) -> None:
        self._execute(
            self._client.table("outfits")
            .update({"image_path": image_path})
            .eq("user_id", user_id)
            .eq("id", outfit_id)
        )

    def image_path_for_user(self, user_id: str, outfit_id: str) -> str | None:
        response = self._execute(
            self._client.table("outfits")
            .select("image_path")
            .eq("user_id", user_id)
            .eq("id", outfit_id)
            .maybe_single()
        )
        return response.data.get("image_path") if response.data else None

    @staticmethod
    def _execute(query):
        try:
            return query.execute()
        except APIError as error:
            logger.error("Supabase database request failed code=%s", error.code)
            raise

    @staticmethod
    def _to_domain(row: dict) -> Garment:
        created_at = row.get("created_at")
        return Garment(
            garment_id=row["id"],
            garment_type=GarmentType(row["garment_type"]),
            color=row.get("color"),
            pattern=row.get("pattern"),
            formality=row.get("formality"),
            created_at=datetime.fromisoformat(created_at) if created_at else None,
        )
