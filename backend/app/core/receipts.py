"""Signature et URL publique de vérification des reçus."""

import hashlib
import hmac
from urllib.parse import urlencode
from uuid import UUID

from app.core.config import settings


def sign_receipt(school_id: UUID, number: str) -> str:
    """Signature HMAC courte, vérifiable sans authentification."""
    if not settings.receipt_hmac_secret:
        raise RuntimeError("RECEIPT_HMAC_SECRET doit être défini dans l'environnement")
    message = f"{school_id}:{number}".encode()
    signature = hmac.new(
        settings.receipt_hmac_secret.encode("utf-8"), message, hashlib.sha256
    ).hexdigest()
    return signature[:24]


def verify_signature(school_id: UUID, number: str, signature: str) -> bool:
    """Comparaison à temps constant pour la vérification publique."""
    return hmac.compare_digest(sign_receipt(school_id, number), signature)


def verify_url(school_id: UUID, number: str) -> str:
    """Lien public encodé, inséré dans le QR code du reçu."""
    query = urlencode(
        {
            "school_id": str(school_id),
            "number": number,
            "signature": sign_receipt(school_id, number),
        }
    )
    base = settings.public_api_url.rstrip("/")
    return f"{base}/api/v1/public/receipts/verify?{query}"
