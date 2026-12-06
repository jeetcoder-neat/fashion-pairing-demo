"""Pydantic contracts for Supabase Auth endpoints."""

from uuid import UUID

from pydantic import BaseModel, EmailStr, SecretStr


class AuthCredentials(BaseModel):
    email: EmailStr
    password: SecretStr


class AuthUser(BaseModel):
    id: UUID
    email: EmailStr | None


class AuthSession(BaseModel):
    access_token: str
    refresh_token: str
    expires_at: int | None = None
    token_type: str


class AuthResponse(BaseModel):
    user: AuthUser
    session: AuthSession | None
    email_confirmation_required: bool = False
