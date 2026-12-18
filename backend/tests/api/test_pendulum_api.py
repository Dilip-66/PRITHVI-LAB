"""API tests for the pendulum experiment endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_demo_endpoint_removed(client):
    """The demo endpoint must no longer be publicly available."""
    response = client.get("/api/v1/pendulum/demo")

    assert response.status_code == 404


def test_demo_trials_constant_removed(client):
    """The canned DEMO_TRIALS data must not be served by any endpoint."""
    response = client.get("/api/v1/pendulum/demo")

    assert response.status_code == 404


def test_simulate_custom_inputs(client):
    response = client.post(
        "/api/v1/pendulum/simulate",
        json={
            "length_m": 0.5,
            "gravity_m_s2": 9.81,
            "amplitude_deg": 30,
            "trial_times_s": [14.1, 14.3, 14.2],
            "oscillations_per_trial": 10,
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["inputs"]["length_m"] == 0.5
    assert body["experiment"]["number_of_trials"] == 3
    assert body["experiment"]["standard_deviation_s"] is not None


def test_simulate_without_trials_returns_no_experiment(client):
    response = client.post(
        "/api/v1/pendulum/simulate",
        json={"length_m": 1.0},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["experiment"] is None
    assert body["comparison"]["comparisons"]["experiment"]["available"] is False


def test_theory_endpoint(client):
    response = client.post(
        "/api/v1/pendulum/theory",
        json={"length_m": 1.0, "gravity_m_s2": 9.81},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["period_s"] == pytest.approx(2.0061, abs=1e-3)
    assert body["frequency_hz"] == pytest.approx(0.4985, abs=1e-3)


@pytest.mark.parametrize(
    "payload",
    [
        {"length_m": 0},
        {"length_m": -1},
        {"length_m": 1, "gravity_m_s2": 0},
        {"length_m": 1, "amplitude_deg": 0},
        {"length_m": 1, "amplitude_deg": 90},
        {"length_m": 1, "amplitude_deg": 120},
    ],
)
def test_invalid_inputs_are_rejected(client, payload):
    response = client.post("/api/v1/pendulum/simulate", json=payload)
    assert response.status_code == 422


def test_trial_times_must_be_positive(client):
    response = client.post(
        "/api/v1/pendulum/simulate",
        json={"length_m": 1.0, "trial_times_s": [-1.0]},
    )

    assert response.status_code == 422
