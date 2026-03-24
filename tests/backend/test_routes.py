import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

MOCK_RESULT = {
    "category": "billing",
    "confidence": 0.92,
    "scores": {"billing": 0.92, "technical": 0.03, "account": 0.02, "shipping": 0.02, "returns": 0.01},
    "routing": {"department": "Finance Team", "priority": "high", "sla_hours": 4},
    "model_used": "tfidf",
}


@patch("app.core.service.route_ticket", new_callable=AsyncMock)
def test_route_endpoint(mock_route):
    mock_route.return_value = MOCK_RESULT
    response = client.post("/api/v1/route", json={"text": "I was charged twice"})
    assert response.status_code == 200
    assert response.json()["category"] == "billing"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
