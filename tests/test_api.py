"""Automated API and metrics tests for CloudOps AI."""

from fastapi.testclient import TestClient
import pytest

from app.main import app


@pytest.fixture(scope="module")
def client():
    """Create a TestClient with FastAPI lifespan events enabled."""
    with TestClient(app) as test_client:
        yield test_client


def test_root_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"
    assert "/health" in data["endpoints"]
    assert "/predict" in data["endpoints"]
    assert "/metrics" in data["endpoints"]


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True


def test_predict_valid_high_risk(client: TestClient) -> None:
    payload = {"temperature": 32, "humidity": 70, "traffic": 312}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk"] in {"LOW", "MEDIUM", "HIGH"}
    assert data["risk"] == "HIGH"
    assert 0.0 <= data["score"] <= 1.0


def test_predict_valid_low_risk(client: TestClient) -> None:
    payload = {"temperature": 14, "humidity": 30, "traffic": 40}
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk"] == "LOW"
    assert 0.0 <= data["score"] <= 1.0


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {"temperature": 32, "humidity": 70},  # missing traffic
        {"temperature": 200, "humidity": 70, "traffic": 100},  # temperature out of range
        {"temperature": 25, "humidity": -5, "traffic": 100},  # negative humidity
        {"temperature": 25, "humidity": 50, "traffic": -10},  # negative traffic
        {"temperature": "hot", "humidity": 50, "traffic": 100},  # invalid type
        {"temperature": 25, "humidity": 50, "traffic": 100, "extra": 1},  # unexpected field
    ],
)
def test_predict_invalid_input(client: TestClient, invalid_payload: dict) -> None:
    response = client.post("/predict", json=invalid_payload)
    assert response.status_code == 422


def test_metrics_endpoint(client: TestClient) -> None:
    # Ensure both a prediction and an error have been recorded before scraping /metrics
    client.post("/predict", json={"temperature": 32, "humidity": 70, "traffic": 312})
    client.post("/predict", json={"temperature": 999, "humidity": 70, "traffic": 312})

    response = client.get("/metrics")
    assert response.status_code == 200
    body = response.text

    assert "cloudops_http_requests_total" in body
    assert "cloudops_http_errors_total" in body
    assert "cloudops_http_request_duration_seconds" in body
    assert "cloudops_prediction_requests_total" in body
    assert "cloudops_model_ready 1.0" in body
