"""Gemini outfit preview generation."""

import os
import logging
from pathlib import Path
from time import perf_counter

from google import genai

from fashion_pairing_api.domain.wardrobe.models import Garment
from fashion_pairing_api.settings import GEMINI_TIMEOUT_SECONDS

PROMPT = Path(__file__).with_name("prompts") / "outfit_preview.txt"
logger = logging.getLogger(__name__)


class OutfitImageGenerator:
    def __init__(self, client: genai.Client):
        self._client = client

    def generate(
        self, shirt: Garment, pants: Garment, mannequin: str,
        timeout_seconds: float = GEMINI_TIMEOUT_SECONDS,
        request_id: str = "-",
    ) -> str:
        model = os.getenv("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1")
        started = perf_counter()
        logger.info("Gemini request status=started request_id=%s operation=outfit_image model=%s timeout_seconds=%.1f", request_id, model, timeout_seconds)
        prompt = PROMPT.read_text().format(
            shirt_color=shirt.color or "unspecified color",
            shirt_pattern=shirt.pattern or "solid",
            shirt_formality=shirt.formality or "everyday",
            pants_color=pants.color or "unspecified color",
            pants_pattern=pants.pattern or "solid",
            pants_formality=pants.formality or "everyday",
            mannequin=mannequin,
        )
        try:
            response = self._client.interactions.create(
                model=model,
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
        except Exception:
            logger.exception(
                "Gemini request status=failed request_id=%s operation=outfit_image model=%s duration_ms=%d",
                request_id, model, (perf_counter() - started) * 1000,
            )
            raise
        logger.info(
            "Gemini request status=%s request_id=%s operation=outfit_image model=%s interaction_id=%s duration_ms=%d",
            getattr(response, "status", "completed"), request_id, model,
            getattr(response, "id", None), (perf_counter() - started) * 1000,
        )
        return image.data
