"""FastAPI application setup and shared Gemini client lifecycle."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from google import genai

from fashion_pairing_api.api.pair.router import router as pair_router
from fashion_pairing_api.api.recommend.router import router as recommend_router
from fashion_pairing_api.llm import FashionLLM

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key) if api_key else None
    app.state.fashion_llm = FashionLLM(client) if client else None
    try:
        yield
    finally:
        if client:
            client.close()


app = FastAPI(title="Fashion Pairing API", version="0.4.0", lifespan=lifespan)
app.include_router(pair_router)
app.include_router(recommend_router)
