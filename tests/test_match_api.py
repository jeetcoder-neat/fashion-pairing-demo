"""Tests for the HTTP contract without making external Gemini calls."""

import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

import fashion_pairing_api.app as api
from fashion_pairing_api.app import app

PAIR = {
    "top": {"category": "top", "color": "white", "pattern": "solid", "formality": "casual"},
    "bottom": {"category": "bottom", "color": "blue", "pattern": "denim_wash", "formality": "casual"},
}


def test_match_returns_structured_gemini_result(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    class FakeModels:
        def generate_content(self, **kwargs):
            assert "Top:" in kwargs["contents"]
            assert kwargs["config"].temperature == 0
            assert not fake_client.closed
            return SimpleNamespace(
                text=json.dumps({"score": 86, "verdict": "good", "explanation": "The casual pieces coordinate."})
            )

    class FakeClient:
        closed = False

        def __init__(self, api_key):
            assert api_key == "test-key"
            self.models = FakeModels()

        def close(self):
            self.closed = True

    fake_client = None
    client_creation_count = 0

    def create_client(api_key):
        nonlocal fake_client, client_creation_count
        fake_client = FakeClient(api_key)
        client_creation_count += 1
        return fake_client

    monkeypatch.setattr(api.genai, "Client", create_client)

    with TestClient(app) as client:
        response = client.post("/match", json=PAIR)

        assert response.status_code == 200
        assert response.json()["score"] == 86
        assert response.json()["verdict"] == "good"
        assert client.post("/match", json=PAIR).status_code == 200
        assert client_creation_count == 1

    assert fake_client.closed


def test_match_requires_gemini_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with TestClient(app) as client:
        response = client.post("/match", json=PAIR)

    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_match_rejects_wrong_categories_before_calling_gemini():
    invalid_pair = {**PAIR, "bottom": {**PAIR["bottom"], "category": "top"}}

    with TestClient(app) as client:
        response = client.post("/match", json=invalid_pair)

    assert response.status_code == 422


def test_gemini_api_failure_is_logged_without_exposing_key(monkeypatch, caplog):
    from google.genai import errors

    api_key = "test-secret-key"
    monkeypatch.setenv("GEMINI_API_KEY", api_key)

    class FakeModels:
        def generate_content(self, **kwargs):
            raise errors.APIError(429, {"error": {"message": "quota exceeded"}})

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

        def close(self):
            pass

    monkeypatch.setattr(api.genai, "Client", FakeClient)

    with TestClient(app) as client:
        response = client.post("/match", json=PAIR)

    assert response.status_code == 502
    assert "Gemini API failure code=429: quota exceeded" in caplog.text
    assert api_key not in caplog.text


def test_recommend_returns_opposite_category(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    class FakeModels:
        def generate_content(self, **kwargs):
            assert "opposite category" in kwargs["contents"]
            assert kwargs["config"].response_mime_type == "application/json"
            return SimpleNamespace(text=json.dumps({
                "item_y": {
                    "category": "bottom", "color": "black", "pattern": "solid",
                    "formality": "casual",
                },
                "explanation": "Black trousers balance the light casual top.",
            }))

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

        def close(self):
            pass

    monkeypatch.setattr(api.genai, "Client", FakeClient)

    with TestClient(app) as client:
        response = client.post("/recommend", json={"item_x": PAIR["top"]})

    assert response.status_code == 200
    assert response.json()["item_y"]["category"] == "bottom"
    assert response.json()["explanation"]


def test_recommend_rejects_same_category_from_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    class FakeModels:
        def generate_content(self, **kwargs):
            return SimpleNamespace(text=json.dumps({
                "item_y": {
                    "category": "top", "color": "black", "pattern": "solid",
                    "formality": "casual",
                },
                "explanation": "Another top.",
            }))

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

        def close(self):
            pass

    monkeypatch.setattr(api.genai, "Client", FakeClient)

    with TestClient(app) as client:
        response = client.post("/recommend", json={"item_x": PAIR["top"]})

    assert response.status_code == 502
    assert response.json()["detail"] == "Gemini returned an invalid recommendation."


def test_recommend_requires_one_supported_item():
    response = TestClient(app).post("/recommend", json={"item_x": {"category": "dress"}})

    assert response.status_code == 422
