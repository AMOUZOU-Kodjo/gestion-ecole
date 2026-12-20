"""Intégrations e-mail avec de faux clients (aucun appel réseau)."""

import pytest

from app.core.config import settings
from app.integrations.email import send_email, send_password_reset


def test_brevo_utilise_l_api_https(monkeypatch: pytest.MonkeyPatch) -> None:
    """En production, aucun SMTP : appel HTTPS avec la clé API et un timeout."""
    capture: dict[str, object] = {}

    class FausseReponse:
        def raise_for_status(self) -> None:
            return None

    def faux_post(url: str, headers: dict[str, str], json: dict[str, object], timeout: float):
        capture.update(url=url, headers=headers, json=json, timeout=timeout)
        return FausseReponse()

    monkeypatch.setattr("app.integrations.email.httpx.post", faux_post)
    monkeypatch.setattr(settings, "email_backend", "brevo")
    monkeypatch.setattr(settings, "brevo_api_key", "cle-de-test")

    send_email("parent@exemple.tg", "Objet", "<p>Bonjour</p>")

    assert capture["url"] == "https://api.brevo.com/v3/smtp/email"
    assert capture["headers"]["api-key"] == "cle-de-test"
    assert capture["timeout"] == 10.0
    assert capture["json"]["to"] == [{"email": "parent@exemple.tg"}]


def test_mailpit_utilise_le_smtp_local(monkeypatch: pytest.MonkeyPatch) -> None:
    """En développement, Mailpit reçoit le message."""
    appels: list[object] = []

    class FauxSMTP:
        def __init__(self, host: str, port: int, timeout: float) -> None:
            appels.append((host, port, timeout))

        def __enter__(self) -> "FauxSMTP":
            return self

        def __exit__(self, *args: object) -> bool:
            return False

        def send_message(self, message: object) -> None:
            appels.append(message)

    monkeypatch.setattr("app.integrations.email.smtplib.SMTP", FauxSMTP)
    monkeypatch.setattr(settings, "email_backend", "smtp")

    send_email("parent@exemple.tg", "Objet", "<p>Bonjour</p>")

    assert appels[0] == (settings.smtp_host, settings.smtp_port, 5)


def test_lien_de_reinitialisation_contient_le_jeton(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Le lien pointe vers le frontend, jamais vers l'API."""
    capture: dict[str, str] = {}
    monkeypatch.setattr(
        "app.integrations.email.send_email",
        lambda to, subject, body: capture.update(to=to, subject=subject, body=body),
    )

    send_password_reset("parent@exemple.tg", "jeton.de.test")

    assert capture["to"] == "parent@exemple.tg"
    assert "reinitialisation?token=jeton.de.test" in capture["body"]
