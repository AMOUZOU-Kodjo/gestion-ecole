"""Le format d'erreur est identique pour toutes les routes."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import ApiError, api_error_handler, validation_error_handler


def test_erreur_utilise_le_format_uniforme() -> None:
    """code HTTP, `code`, `message` et `details` sont toujours présents."""
    application = FastAPI()
    application.add_exception_handler(ApiError, api_error_handler)

    @application.get("/__erreur")
    def erreur() -> None:
        raise ApiError(409, "TEST_CONFLIT", "Conflit de test", {"cle": "valeur"})

    with TestClient(application) as client:
        response = client.get("/__erreur")

    assert response.status_code == 409
    assert response.json() == {
        "error": {
            "code": "TEST_CONFLIT",
            "message": "Conflit de test",
            "details": {"cle": "valeur"},
        }
    }


def test_erreur_de_validation_utilise_le_format_uniforme() -> None:
    """Une charge utile invalide renvoie 422 dans le format de D005."""
    application = FastAPI()
    application.add_exception_handler(RequestValidationError, validation_error_handler)

    class Entree(BaseModel):
        identifier: str

    @application.post("/__validation")
    def validation(entree: Entree) -> Entree:
        return entree

    with TestClient(application) as client:
        response = client.post("/__validation", json={})

    assert response.status_code == 422
    corps = response.json()
    assert corps["error"]["code"] == "VALIDATION_ERROR"
    assert corps["error"]["details"]["errors"][0]["loc"] == ["body", "identifier"]
