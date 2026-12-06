"""Create users and issue login sessions through Supabase Auth."""

import logging
import os

from fastapi import APIRouter, HTTPException
from supabase_auth.errors import AuthError, AuthRetryableError

from fashion_pairing_api.api.auth.schemas import (
    AuthCredentials,
    AuthResponse,
    AuthSession,
    AuthUser,
)
from fashion_pairing_api.services.auth import SupabaseAuthService
from fashion_pairing_api.settings import supabase_url

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])


def _auth_service() -> SupabaseAuthService:
    url = supabase_url()
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY")
    if not url or not key:
        raise HTTPException(status_code=503, detail="Supabase Auth is not configured.")
    return SupabaseAuthService(url, key)


def _response(result) -> AuthResponse:
    if result.user is None:
        raise HTTPException(status_code=502, detail="Supabase Auth returned no user.")
    session = result.session
    return AuthResponse(
        user=AuthUser(id=result.user.id, email=result.user.email),
        session=(
            AuthSession(
                access_token=session.access_token,
                refresh_token=session.refresh_token,
                expires_at=session.expires_at,
                token_type=session.token_type,
            )
            if session
            else None
        ),
        email_confirmation_required=session is None,
    )


def _run_auth(operation: str, credentials: AuthCredentials) -> AuthResponse:
    service = _auth_service()
    try:
        if operation == "signup":
            frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").rstrip("/")
            result = service.sign_up(
                credentials.email,
                credentials.password.get_secret_value(),
                f"{frontend_origin}/auth/confirmed",
            )
        else:
            result = service.sign_in(credentials.email, credentials.password.get_secret_value())
        return _response(result)
    except AuthRetryableError as error:
        logger.warning("Supabase Auth temporarily unavailable (%s)", type(error).__name__)
        raise HTTPException(
            status_code=503, detail="Authentication service is temporarily unavailable."
        ) from error
    except AuthError as error:
        logger.info("Supabase %s rejected (%s)", operation, type(error).__name__)
        status_code = 400 if operation == "signup" else 401
        detail = (
            "Could not create account." if operation == "signup" else "Invalid email or password."
        )
        raise HTTPException(status_code=status_code, detail=detail) from error
    except HTTPException:
        raise
    except Exception as error:
        logger.error("Unexpected Supabase %s error (%s)", operation, type(error).__name__)
        raise HTTPException(
            status_code=503, detail="Authentication service is temporarily unavailable."
        ) from error


@router.post("/signup", response_model=AuthResponse, status_code=201)
def sign_up(credentials: AuthCredentials) -> AuthResponse:
    return _run_auth("signup", credentials)


@router.post("/login", response_model=AuthResponse)
def sign_in(credentials: AuthCredentials) -> AuthResponse:
    return _run_auth("login", credentials)
