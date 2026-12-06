"""Gemini garment thumbnail generation."""

import base64
import os
from pathlib import Path

from google import genai

from fashion_pairing_api.domain.wardrobe.models import Garment

PROMPT = Path(__file__).with_name("prompts") / "garment_thumbnail.txt"


class GarmentImageGenerator:
    def __init__(self, client: genai.Client):
        self._client = client

    def generate(self, garment: Garment, mannequin: str) -> bytes:
        prompt = PROMPT.read_text().format(
            type=garment.garment_type.value,
            color=garment.color or "unspecified color",
            pattern=garment.pattern or "solid",
            formality=garment.formality or "everyday",
            mannequin=mannequin,
        )
        response = self._client.interactions.create(
            model=os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1"),
            input=prompt,
            response_format={
                "type": "image",
                "mime_type": "image/png",
                "aspect_ratio": "1:1",
                "image_size": "1K",
            },
        )
        image = next((part for part in response.outputs or [] if part.type == "image"), None)
        if not image or not image.data:
            raise ValueError("Gemini did not return an image.")
        return base64.b64decode(image.data)
