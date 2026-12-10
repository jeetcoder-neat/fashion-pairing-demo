"""FastAPI application setup and shared Gemini client lifecycle."""

import os
import re
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import types

from fashion_pairing_api.api.auth.router import router as auth_router
from fashion_pairing_api.api.pair.router import router as pair_router
from fashion_pairing_api.api.recommend.router import router as recommend_router
from fashion_pairing_api.api.wardrobe.router import router as wardrobe_router
from fashion_pairing_api.api.wardrobe.router import wardrobe_router as wardrobe_api_router
from fashion_pairing_api.api.wardrobe.calendar_router import router as calendar_router
from fashion_pairing_api.api.wardrobe.ootd_router import router as ootd_router
from fashion_pairing_api.llm import FashionLLM
from fashion_pairing_api.image_generation import CloudflareOutfitImageGenerator
from fashion_pairing_api.settings import (
    GEMINI_TIMEOUT_SECONDS,
    outfit_image_generation_enabled,
    supabase_url as get_supabase_url,
)
from supabase import create_client

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    image_generation_enabled = outfit_image_generation_enabled()
    api_key = os.getenv("GEMINI_API_KEY")
    client = (
        genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=GEMINI_TIMEOUT_SECONDS * 1000),
        )
        if api_key
        else None
    )
    app.state.fashion_llm = FashionLLM(client) if client else None
    app.state.outfit_image_generation_enabled = image_generation_enabled
    cloudflare_account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    cloudflare_api_token = os.getenv("CLOUDFLARE_API_TOKEN")
    if image_generation_enabled and not (cloudflare_account_id and cloudflare_api_token):
        logger.warning("Outfit image generation is enabled but Cloudflare credentials are missing")
    app.state.outfit_image_generator = (
        CloudflareOutfitImageGenerator(
            cloudflare_account_id,
            cloudflare_api_token,
            os.getenv(
                "CLOUDFLARE_IMAGE_MODEL",
                "@cf/black-forest-labs/flux-2-klein-4b",
            ),
        )
        if image_generation_enabled and cloudflare_account_id and cloudflare_api_token
        else None
    )
    supabase_url = get_supabase_url()
    supabase_key = os.getenv("SUPABASE_SECRET_KEY")
    app.state.supabase = (
        create_client(supabase_url, supabase_key) if supabase_url and supabase_key else None
    )
    try:
        yield
    finally:
        if client:
            client.close()
        if app.state.supabase:
            app.state.supabase.auth.close()
            app.state.supabase.postgrest.session.close()


app = FastAPI(title="Fashion Pairing API", version="0.6.0", lifespan=lifespan)


@app.middleware("http")
async def add_request_id(request: Request, call_next) -> Response:
    supplied_id = request.headers.get("X-Request-ID", "")
    request_id = supplied_id if re.fullmatch(r"[A-Za-z0-9._-]{1,64}", supplied_id) else str(uuid4())
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")],
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
    expose_headers=["X-Request-ID"],
)
app.include_router(auth_router)
app.include_router(pair_router)
app.include_router(recommend_router)
app.include_router(wardrobe_router)
app.include_router(wardrobe_api_router)
app.include_router(calendar_router)
app.include_router(ootd_router)
