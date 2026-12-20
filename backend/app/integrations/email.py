"""Envoi d'e-mails : Mailpit (SMTP) en local, Brevo (API HTTPS) en production."""

import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailSender(Protocol):
    """Interface minimale, remplaçable dans les tests."""

    def send(self, to: str, subject: str, body: str) -> None: ...


class SmtpEmailSender:
    """Mailpit en développement."""

    def send(self, to: str, subject: str, body: str) -> None:
        """Envoyer via le serveur SMTP configuré."""
        message = EmailMessage()
        message["From"] = f"{settings.mail_from_name} <{settings.mail_from_email}>"
        message["To"] = to
        message["Subject"] = subject
        message.set_content("Réinitialisation du mot de passe : voir le lien dans le message.")
        message.add_alternative(body, subtype="html")
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as server:
            server.send_message(message)


class BrevoEmailSender:
    """Brevo par API HTTPS (aucun port SMTP en production)."""

    def send(self, to: str, subject: str, body: str) -> None:
        """Envoyer un e-mail transactionnel via Brevo."""
        response = httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={"api-key": settings.brevo_api_key, "Content-Type": "application/json"},
            json={
                "sender": {
                    "email": settings.mail_from_email,
                    "name": settings.mail_from_name,
                },
                "to": [{"email": to}],
                "subject": subject,
                "htmlContent": body,
            },
            timeout=10.0,
        )
        response.raise_for_status()


def get_sender() -> EmailSender:
    """Choisir le backend à partir de la configuration."""
    if settings.email_backend == "brevo":
        return BrevoEmailSender()
    return SmtpEmailSender()


def send_email(to: str, subject: str, body: str) -> None:
    """Ne jamais bloquer une opération métier pour un e-mail."""
    try:
        get_sender().send(to, subject, body)
    except Exception:
        logger.exception("Échec de l'envoi d'e-mail (non bloquant)")


def send_password_reset(to: str, token: str) -> None:
    """Envoyer le lien de réinitialisation au parent ou au directeur."""
    url = f"{settings.frontend_url.rstrip('/')}/reinitialisation?token={token}"
    corps = (
        "<p>Bonjour,</p>"
        "<p>Vous pouvez réinitialiser votre mot de passe en suivant ce lien :</p>"
        f'<p><a href="{url}">Réinitialiser mon mot de passe</a></p>'
        "<p>Si vous n'êtes pas à l'origine de cette demande, ignorez ce message.</p>"
    )
    send_email(to, "Réinitialisation du mot de passe", corps)
