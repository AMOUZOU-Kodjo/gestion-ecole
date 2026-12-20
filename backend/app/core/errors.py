"""Format d'erreur uniforme de l'API."""

from typing import Any, cast

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ApiError(Exception):
    """Erreur métier ou technique renvoyée au client avec un code stable."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(message)


async def api_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Convertit une `ApiError` en réponse JSON conforme à la convention."""
    erreur = cast(ApiError, exc)
    return JSONResponse(
        status_code=erreur.status_code,
        content={
            "error": {
                "code": erreur.code,
                "message": erreur.message,
                "details": erreur.details,
            }
        },
    )


async def validation_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Convertit les erreurs Pydantic/FastAPI dans le même format que les autres."""
    erreur = cast(RequestValidationError, exc)
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Données de requête invalides",
                "details": {"errors": jsonable_encoder(erreur.errors())},
            }
        },
    )
