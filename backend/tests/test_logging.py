"""Les journaux ne révèlent ni secret ni donnée de requête."""

import logging

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.logging import SlowRequestMiddleware, logger

SECRET = "jeton-ne-pas-journaliser"


def test_requete_lente_journalise_sans_query_string(
    caplog: pytest.LogCaptureFixture,
) -> None:
    application = FastAPI()
    application.add_middleware(SlowRequestMiddleware, threshold_ms=0)

    @application.get("/api/v1/exemple")
    def exemple() -> dict[str, str]:
        return {"ok": "oui"}

    with caplog.at_level(logging.WARNING, logger=logger.name):
        response = TestClient(application).get("/api/v1/exemple", params={"token": SECRET})

    assert response.status_code == 200
    message = caplog.text
    assert "slow_request" in message
    assert "path=/api/v1/exemple" in message
    assert "status=200" in message
    assert "duration_ms=" in message
    assert SECRET not in message


def test_requete_rapide_n_est_pas_journalisee(caplog: logging.LogRecord) -> None:
    application = FastAPI()
    application.add_middleware(SlowRequestMiddleware, threshold_ms=60000)

    @application.get("/rapide")
    def rapide() -> dict[str, str]:
        return {"ok": "oui"}

    with caplog.at_level(logging.WARNING, logger=logger.name):
        assert TestClient(application).get("/rapide").status_code == 200

    assert "slow_request" not in caplog.text
