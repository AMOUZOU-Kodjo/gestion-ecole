"""Limitation des tentatives de connexion, par adresse IP et identifiant.

En mémoire pour le MVP ; une implémentation Redis prendra le relais en phase 2.
"""

import time
from collections import defaultdict

from app.core.errors import ApiError


class LoginRateLimiter:
    """Fenêtre glissante simple, sans dépendance externe."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 60) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._events: dict[tuple[str, str], list[float]] = defaultdict(list)

    def check(self, ip: str, identifier: str) -> None:
        """Refuser si la fenêtre est pleine."""
        key = (ip, identifier)
        now = time.monotonic()
        self._events[key] = [
            moment for moment in self._events[key] if now - moment < self.window_seconds
        ]
        if len(self._events[key]) >= self.max_attempts:
            raise ApiError(429, "TOO_MANY_ATTEMPTS", "Trop de tentatives, réessayez plus tard")

    def record_failure(self, ip: str, identifier: str) -> None:
        """Enregistrer un échec de connexion."""
        self._events[(ip, identifier)].append(time.monotonic())

    def clear(self, ip: str, identifier: str) -> None:
        """Effacer l'historique après une connexion réussie."""
        self._events.pop((ip, identifier), None)

    def reset(self) -> None:
        """Vider l'état (utile dans les tests)."""
        self._events.clear()


login_limiter = LoginRateLimiter()
