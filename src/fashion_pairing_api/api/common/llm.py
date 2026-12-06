"""Shared LLM dependency and HTTP error mapping."""

import logging
from collections.abc import Callable
from typing import TypeVar

from fastapi import HTTPException, Request
from google.genai import errors
from pydantic import ValidationError

from fashion_pairing_api.llm import FashionLLM

logger = logging.getLogger(__name__)
T = TypeVar("T")


def get_fashion_llm(request: Request) -> FashionLLM:
    llm = request.app.state.fashion_llm
    if llm is None:
        raise HTTPException(status_code=503, detail="Set GEMINI_API_KEY to enable the API.")
    return llm


def run_llm(operation: str, call: Callable[[], T], request_id: str = "-") -> T:
    try:
        return call()
    except errors.APIError as error:
        logger.error("Gemini API failure request_id=%s operation=%s code=%s: %s", request_id, operation, error.code, error.message)
        raise HTTPException(status_code=502, detail="Gemini request failed.") from error
    except ValidationError as error:
        logger.warning("Gemini returned invalid %s data request_id=%s: %s", operation, request_id, error.errors(include_input=False))
        raise HTTPException(status_code=502, detail=f"Gemini returned an invalid {operation} result.") from error
