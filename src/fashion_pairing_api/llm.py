"""Gemini calls and prompt loading for fashion pairing tasks."""

import os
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


class FashionLLM:
    def __init__(self, client: genai.Client):
        self._client = client

    def match(self, top: ItemMetadata, bottom: ItemMetadata) -> PairResponse:
        prompt = self._prompt("match.txt", f"Top: {top.model_dump_json()}\nBottom: {bottom.model_dump_json()}")
        return self._generate(prompt, PairResponse)

    def recommend(self, item_x: ItemMetadata) -> RecommendResponse:
        prompt = self._prompt("recommend.txt", f"Item X: {item_x.model_dump_json()}")
        return self._generate(prompt, RecommendResponse)

    @staticmethod
    def _prompt(filename: str, item_data: str) -> str:
        return f"{(PROMPT_DIR / filename).read_text()}\n\n{item_data}"

    def _generate(self, prompt: str, response_model: type[T]) -> T:
        response = self._client.models.generate_content(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=response_model,
                temperature=0,
            ),
        )
        return response_model.model_validate_json(response.text or "")
