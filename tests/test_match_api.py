"""Tests for the HTTP contract without making external Gemini calls."""

import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

import fashion_pairing_api.app as api
from fashion_pairing_api.app import app

client = TestClient(app)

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
            return SimpleNamespace(
                text=json.dumps({"score": 86, "verdict": "good", "explanation": "The casual pieces coordinate."})
            )

    class FakeClient:
        def __init__(self, api_key):
            assert api_key == "test-key"
            self.models = FakeModels()

    monkeypatch.setattr(api.genai, "Client", FakeClient)

    response = client.post("/match", json=PAIR)

    assert response.status_code == 200
    assert response.json()["score"] == 86
    assert response.json()["verdict"] == "good"


def test_match_requires_gemini_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    response = client.post("/match", json=PAIR)

    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


def test_match_rejects_wrong_categories_before_calling_gemini():
    invalid_pair = {**PAIR, "bottom": {**PAIR["bottom"], "category": "top"}}

    response = client.post("/match", json=invalid_pair)

    assert response.status_code == 422
