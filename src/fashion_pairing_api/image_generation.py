"""Gemini outfit preview generation."""

import os
from pathlib import Path

from google import genai

from fashion_pairing_api.domain.wardrobe.models import Garment
from fashion_pairing_api.settings import GEMINI_TIMEOUT_SECONDS

PROMPT = Path(__file__).with_name("prompts") / "outfit_preview.txt"


class OutfitImageGenerator:
    def __init__(self, client: genai.Client):
        self._client = client

    def generate(
        self, shirt: Garment, pants: Garment, mannequin: str,
        timeout_seconds: float = GEMINI_TIMEOUT_SECONDS,
    ) -> str:
        prompt = PROMPT.read_text().format(
            shirt_color=shirt.color or "unspecified color",
            shirt_pattern=shirt.pattern or "solid",
            shirt_formality=shirt.formality or "everyday",
            pants_color=pants.color or "unspecified color",
            pants_pattern=pants.pattern or "solid",
            pants_formality=pants.formality or "everyday",
            mannequin=mannequin,
        )
        response = self._client.interactions.create(
            model=os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1"),
            input=prompt,
            response_format={
                "type": "image",
                "mime_type": "image/jpeg",
                "aspect_ratio": "1:1",
                "image_size": "1K",
            },
            timeout=timeout_seconds,
        )
        image = response.output_image
        if not image or not image.data:
            raise ValueError("Gemini did not return an image.")
        return image.data
