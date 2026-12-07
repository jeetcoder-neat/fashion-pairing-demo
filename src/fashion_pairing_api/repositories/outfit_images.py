"""Private Supabase Storage for saved outfit previews."""

import base64
import binascii
import logging
from uuid import UUID

from supabase import Client

logger = logging.getLogger(__name__)
BUCKET = "outfit-previews"
SIGNED_URL_SECONDS = 3600
MAX_IMAGE_BYTES = 5 * 1024 * 1024
IMAGE_TYPES = {
    "image/jpeg": ("jpg", b"\xff\xd8\xff"),
    "image/png": ("png", b"\x89PNG\r\n\x1a\n"),
    "image/webp": ("webp", b"RIFF"),
}


class OutfitImageRepository:
    def __init__(self, client: Client):
        self._bucket = client.storage.from_(BUCKET)

    def save_for_user(
        self, user_id: str, outfit_id: str, image_bytes: bytes, mime_type: str
    ) -> str:
        extension = IMAGE_TYPES[mime_type][0]
        path = f"{user_id}/{UUID(outfit_id)}.{extension}"
        self._bucket.upload(
            path,
            image_bytes,
            {"content-type": mime_type, "cache-control": str(SIGNED_URL_SECONDS)},
        )
        return path

    def signed_url(self, path: str) -> str:
        result = self._bucket.create_signed_url(path, SIGNED_URL_SECONDS)
        url = result.get("signedURL") or result.get("signedUrl")
        if not url:
            raise ValueError("Supabase did not return a signed outfit image URL")
        return url

    def delete(self, path: str) -> None:
        self._bucket.remove([path])

    @staticmethod
    def decode_image(image_data: str, mime_type: str) -> bytes:
        try:
            image_bytes = base64.b64decode(image_data, validate=True)
        except (ValueError, binascii.Error) as error:
            raise ValueError("Outfit image must be valid base64 data") from error
        if len(image_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Outfit image exceeds the 5 MB limit")
        signature = IMAGE_TYPES[mime_type][1]
        if not image_bytes.startswith(signature):
            raise ValueError("Outfit image data does not match its MIME type")
        if mime_type == "image/webp" and image_bytes[8:12] != b"WEBP":
            raise ValueError("Outfit image data does not match its MIME type")
        return image_bytes
