"""Supabase configuration and authenticated-user dependency."""

import logging
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase_auth.errors import AuthError, AuthRetryableError

from supabase import Client

logger = logging.getLogger(__name__)
bearer = HTTPBearer(auto_error=False)


def get_supabase(request: Request) -> Client:
    client = request.app.state.supabase
    if client is None:
        raise HTTPException(status_code=503, detail="Supabase is not configured.")
    return client


def get_current_user_id(
    client: Annotated[Client, Depends(get_supabase)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="A Supabase access token is required.")
    try:
        return str(client.auth.get_user(credentials.credentials).user.id)
    except AuthRetryableError as error:
        logger.warning("Supabase Auth temporarily unavailable (%s)", type(error).__name__)
        raise HTTPException(status_code=503, detail="Authentication service is temporarily unavailable.") from error
    except AuthError as error:
        raise HTTPException(status_code=401, detail="Invalid Supabase access token.") from error
    except Exception as error:
        logger.error("Unexpected Supabase Auth error (%s)", type(error).__name__)
        raise HTTPException(status_code=503, detail="Authentication service is temporarily unavailable.") from error
