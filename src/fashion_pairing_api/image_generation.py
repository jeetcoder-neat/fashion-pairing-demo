"""Cloudflare Workers AI outfit preview generation."""

import base64
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from fashion_pairing_api.domain.wardrobe.models import Garment
from fashion_pairing_api.settings import GEMINI_TIMEOUT_SECONDS

PROMPT = Path(__file__).with_name("prompts") / "outfit_preview.txt"
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GeneratedImage:
    data: str
    mime_type: str


class CloudflareOutfitImageGenerator:
    def __init__(self, account_id: str, api_token: str, model: str):
        self._url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{quote(account_id, safe='')}/ai/run/{quote(model, safe='@-/')}"
        )
        self._api_token = api_token
        self._model = model

    def generate(
        self,
        shirt: Garment,
        pants: Garment,
        mannequin: str,
        timeout_seconds: float = GEMINI_TIMEOUT_SECONDS,
        request_id: str = "-",
    ) -> GeneratedImage:
        started = perf_counter()
        boundary = f"fashion-pairing-{request_id}"
        logger.info(
            "Cloudflare AI request status=started request_id=%s operation=outfit_image model=%s timeout_seconds=%.1f",
            request_id, self._model, timeout_seconds,
        )
        prompt = PROMPT.read_text().format(
            shirt_color=shirt.color or "unspecified color",
            shirt_pattern=shirt.pattern or "solid",
            shirt_formality=shirt.formality or "everyday",
            pants_color=pants.color or "unspecified color",
            pants_pattern=pants.pattern or "solid",
            pants_formality=pants.formality or "everyday",
            mannequin=mannequin,
        )
        body = _multipart_body(boundary, prompt)
        request = Request(
            self._url,
            data=body,
            headers={
                "Authorization": f"Bearer {self._api_token}",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                payload = json.loads(response.read())
            image_data = payload.get("result", {}).get("image")
            if not image_data:
                raise ValueError("Cloudflare Workers AI did not return an image.")
            image_data = _strip_data_uri(image_data)
            generated = GeneratedImage(image_data, _image_mime_type(image_data))
        except HTTPError as error:
            error_body = error.read().decode("utf-8", errors="replace")[:500]
            logger.error(
                "Cloudflare AI request status=failed request_id=%s operation=outfit_image model=%s http_status=%s response=%s duration_ms=%d",
                request_id, self._model, error.code, error_body,
                (perf_counter() - started) * 1000,
            )
            raise
        except Exception:
            logger.exception(
                "Cloudflare AI request status=failed request_id=%s operation=outfit_image model=%s duration_ms=%d",
                request_id, self._model, (perf_counter() - started) * 1000,
            )
            raise

        logger.info(
            "Cloudflare AI request status=completed request_id=%s operation=outfit_image model=%s mime_type=%s duration_ms=%d",
            request_id, self._model, generated.mime_type,
            (perf_counter() - started) * 1000,
        )
        return generated


def _multipart_body(boundary: str, prompt: str) -> bytes:
    fields = {"prompt": prompt, "width": "1024", "height": "1024"}
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n"
        for name, value in fields.items()
    ]
    return ("".join(parts) + f"--{boundary}--\r\n").encode()


def _strip_data_uri(image_data: str) -> str:
    return image_data.split(",", 1)[1] if image_data.startswith("data:") else image_data


def _image_mime_type(image_data: str) -> str:
    image = base64.b64decode(image_data[:32])
    if image.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if image.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if image.startswith(b"RIFF") and image[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("Cloudflare Workers AI returned an unsupported image format.")
