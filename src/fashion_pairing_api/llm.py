"""Gemini calls and prompt loading for fashion pairing tasks."""

import os
import logging
from time import perf_counter
from pathlib import Path
from typing import TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from fashion_pairing_api.api.pair.schemas import PairResponse
from fashion_pairing_api.api.recommend.schemas import RecommendResponse
from fashion_pairing_api.models.items import ItemMetadata

T = TypeVar("T", bound=BaseModel)
PROMPT_DIR = Path(__file__).with_name("prompts")
logger = logging.getLogger(__name__)


class FashionLLM:
    def __init__(self, client: genai.Client):
        self._client = client

    def match(self, top: ItemMetadata, bottom: ItemMetadata, request_id: str = "-") -> PairResponse:
        prompt = self._prompt("match.txt", f"Top: {top.model_dump_json()}\nBottom: {bottom.model_dump_json()}")
        return self._generate(prompt, PairResponse, "match", request_id)

    def recommend(self, item_x: ItemMetadata, request_id: str = "-") -> RecommendResponse:
        prompt = self._prompt("recommend.txt", f"Item X: {item_x.model_dump_json()}")
        return self._generate(prompt, RecommendResponse, "recommend", request_id)

    @staticmethod
    def _prompt(filename: str, item_data: str) -> str:
        return f"{(PROMPT_DIR / filename).read_text()}\n\n{item_data}"

    def _generate(self, prompt: str, response_model: type[T], operation: str, request_id: str) -> T:
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        started = perf_counter()
        logger.info("Gemini request status=started request_id=%s operation=%s model=%s", request_id, operation, model)
        try:
            response = self._client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_model,
                    temperature=0,
                ),
            )
            result = response_model.model_validate_json(response.text or "")
        except Exception:
            logger.exception(
                "Gemini request status=failed request_id=%s operation=%s model=%s duration_ms=%d",
                request_id, operation, model, (perf_counter() - started) * 1000,
            )
            raise
        logger.info(
            "Gemini request status=completed request_id=%s operation=%s model=%s response_id=%s duration_ms=%d",
            request_id, operation, model, getattr(response, "response_id", None),
            (perf_counter() - started) * 1000,
        )
        return result
