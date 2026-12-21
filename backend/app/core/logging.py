"""Journalisation structurée et détection des requêtes lentes.

Seuls la méthode, le chemin (sans query string), le statut et la durée sont
journalisés : aucun corps, en-tête ou jeton ne peut fuir dans les logs.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("scolarite.http")
LOG_FORMAT = "%(asctime)sZ %(levelname)s %(name)s %(message)s"
DEFAULT_SLOW_MS = 1000


def configure_logging(level: str = "INFO") -> None:
    """Configurer le format de tous les journaux applicatifs."""
    logging.basicConfig(level=level.upper(), format=LOG_FORMAT, force=True)


class SlowRequestMiddleware(BaseHTTPMiddleware):
    """Avertir lorsqu'une requête dépasse le seuil configuré."""

    def __init__(self, app: object, threshold_ms: int = DEFAULT_SLOW_MS) -> None:
        super().__init__(app)  # type: ignore[arg-type]
        self.threshold_ms = threshold_ms

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        debut = time.perf_counter()
        response = await call_next(request)
        duree_ms = (time.perf_counter() - debut) * 1000
        if duree_ms >= self.threshold_ms:
            logger.warning(
                "slow_request method=%s path=%s status=%s duration_ms=%.0f",
                request.method,
                request.url.path,
                response.status_code,
                duree_ms,
            )
        return response
