from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["service"] == "nexusai-api"


def test_liveness_endpoint():
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_readiness_endpoint_when_database_is_healthy(monkeypatch):
    mock_engine = MagicMock()
    mock_connection = MagicMock()

    mock_engine.connect.return_value.__enter__.return_value = mock_connection

    monkeypatch.setattr("app.main.get_engine", lambda: mock_engine)

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {
            "database": "healthy",
        },
    }


def test_readiness_endpoint_when_database_is_unhealthy(monkeypatch):
    mock_engine = MagicMock()

    mock_engine.connect.side_effect = OperationalError(
        "Database connection failed",
        None,
        Exception("Connection refused"),
    )

    monkeypatch.setattr("app.main.get_engine", lambda: mock_engine)

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "checks": {
            "database": "unhealthy",
        },
    }
