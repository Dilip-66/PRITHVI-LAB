
from fastapi.testclient import TestClient
from unittest.mock import Mock

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "application": "PRITHVI LAB API",
        "status": "running",
        "version": "0.1.0",
    }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "prithvi-lab-backend",
        "environment": "development",
    }


def test_api_v1_health_endpoint():
    response = client.get("/api/v1/health/")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "api_version": "v1",
        "application": "PRITHVI LAB API",
    }


def test_liveness_endpoint():
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_api_liveness_endpoint():
    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_readiness_returns_503_without_database(monkeypatch):
    monkeypatch.setattr(app.state, "database", None, raising=False)
    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Database is not configured or available."
    )


def test_readiness_returns_200_when_database_is_healthy(monkeypatch):
    database = Mock()
    database.check_health.return_value = True
    monkeypatch.setattr(app.state, "database", database, raising=False)
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "connected",
    }
    database.check_health.assert_called_once()


def test_readiness_returns_503_when_database_is_unhealthy(monkeypatch):
    database = Mock()
    database.check_health.return_value = False
    monkeypatch.setattr(app.state, "database", database, raising=False)
    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is not healthy."
    database.check_health.assert_called_once()


def test_readiness_returns_503_when_database_check_raises(monkeypatch):
    database = Mock()
    database.check_health.side_effect = RuntimeError("connection lost")
    monkeypatch.setattr(app.state, "database", database, raising=False)
    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is not healthy."
