"""Supabase persistence for user garments."""

import logging
from datetime import datetime

from postgrest.exceptions import APIError

from fashion_pairing_api.domain.wardrobe.models import Garment
from fashion_pairing_api.domain.wardrobe.types import GarmentType
from supabase import Client

logger = logging.getLogger(__name__)


class GarmentInUseError(Exception):
    """Raised when a garment is referenced by a saved outfit."""


class GarmentRepository:
    def __init__(self, client: Client):
        self._client = client

    @staticmethod
    def _execute(query):
        try:
            return query.execute()
        except APIError as error:
            logger.error("Supabase database request failed code=%s", error.code)
            raise

    def list_for_user(self, user_id: str) -> list[Garment]:
        query = (
            self._client.table("garments")
            .select("id, garment_type, color, pattern, formality, image_path, mannequin, created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
        )
        response = self._execute(query)
        return [self._to_domain(row) for row in response.data]

    def add_for_user(self, user_id: str, values: dict) -> Garment:
        query = (
            self._client.table("garments")
            .insert({"user_id": user_id, **values})
            .select("id, garment_type, color, pattern, formality, image_path, mannequin, created_at")
            .single()
        )
        response = self._execute(query)
        return self._to_domain(response.data)

    def get_for_user(self, user_id: str, garment_id: str) -> Garment | None:
        query = (
            self._client.table("garments")
            .select("id, garment_type, color, pattern, formality, image_path, mannequin, created_at")
            .eq("user_id", user_id)
            .eq("id", garment_id)
            .maybe_single()
        )
        response = self._execute(query)
        return self._to_domain(response.data) if response.data else None

    @staticmethod
    def _to_domain(row: dict) -> Garment:
        created_at = row.get("created_at")
        return Garment(
            garment_id=row["id"],
            garment_type=GarmentType(row["garment_type"]),
            color=row.get("color"),
            pattern=row.get("pattern"),
            formality=row.get("formality"),
            image_path=row.get("image_path"),
            mannequin=row.get("mannequin"),
            created_at=datetime.fromisoformat(created_at) if created_at else None,
        )

    def delete_for_user(self, user_id: str, garment_id: str) -> bool:
        try:
            query = (
                self._client.table("garments")
                .delete()
                .eq("user_id", user_id)
                .eq("id", garment_id)
                .select("id")
            )
            response = self._execute(query)
        except APIError as error:
            if error.code == "23503":
                raise GarmentInUseError from error
            raise
        return bool(response.data)

    def image_path_for_user(self, user_id: str, garment_id: str) -> str | None:
        response = self._execute(
            self._client.table("garments").select("image_path").eq("user_id", user_id)
            .eq("id", garment_id).maybe_single()
        )
        return response.data.get("image_path") if response.data else None
