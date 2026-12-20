"""Le format d'erreur est identique pour toutes les routes."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.errors import ApiError, api_error_handler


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
