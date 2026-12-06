"""Supabase Auth operations used by the API."""

from collections.abc import Iterator
from contextlib import contextmanager

from supabase import Client, create_client


class SupabaseAuthService:
    def __init__(self, url: str, publishable_key: str):
        self._url = url
        self._publishable_key = publishable_key

    def sign_up(self, email: str, password: str, email_redirect_to: str | None = None):
        with self._client() as client:
            options = {"email_redirect_to": email_redirect_to} if email_redirect_to else {}
            return client.auth.sign_up({"email": email, "password": password, "options": options})

    def sign_in(self, email: str, password: str):
        with self._client() as client:
            return client.auth.sign_in_with_password({"email": email, "password": password})

    @contextmanager
    def _client(self) -> Iterator[Client]:
        client = create_client(self._url, self._publishable_key)
        try:
            yield client
        finally:
            client.auth.close()
            client.postgrest.session.close()
