"""FastAPI application setup and shared Gemini client lifecycle."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from google import genai

from fashion_pairing_api.api.auth.router import router as auth_router
from fashion_pairing_api.api.pair.router import router as pair_router
from fashion_pairing_api.api.recommend.router import router as recommend_router
from fashion_pairing_api.api.wardrobe.router import router as wardrobe_router
from fashion_pairing_api.api.wardrobe.router import wardrobe_router as wardrobe_api_router
from fashion_pairing_api.llm import FashionLLM
from fashion_pairing_api.image_generation import GarmentImageGenerator
from fashion_pairing_api.settings import supabase_url as get_supabase_url
from supabase import create_client

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key) if api_key else None
    app.state.fashion_llm = FashionLLM(client) if client else None
    app.state.garment_image_generator = GarmentImageGenerator(client) if client else None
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
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")],
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth_router)
app.include_router(pair_router)
app.include_router(recommend_router)
app.include_router(wardrobe_router)
app.include_router(wardrobe_api_router)
