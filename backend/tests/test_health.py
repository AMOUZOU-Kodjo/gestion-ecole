"""La route de santé doit répondre sans toucher à la base de données."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine


def test_health_renvoie_ok(client: TestClient) -> None:
    """Réponse minimale et lisible pour la surveillance externe."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_n_ouvre_aucune_connexion_a_la_base(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Même si la couche base est inutilisable, /health doit répondre."""

    def connexion_interdite(self: Engine, *args: object, **kwargs: object) -> None:
        raise AssertionError("/health ne doit pas ouvrir de connexion à la base")

    monkeypatch.setattr(Engine, "connect", connexion_interdite)

    assert client.get("/health").status_code == 200
