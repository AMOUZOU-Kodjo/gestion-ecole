"""Stockage objet S3-compatible (Cloudflare R2).

Aucun fichier sensible n'est écrit sur le disque du serveur : les reçus sont
générés à la demande, les fichiers privés et les sauvegardes vont dans R2.
Les URL signées donnent un accès temporaire à un objet privé.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import batched
from typing import Any

import boto3
from botocore.config import Config

from app.core.config import settings

MAX_SIGNED_SECONDS = 600
MIN_SIGNED_SECONDS = 60
DELETE_BATCH = 1000


@dataclass(frozen=True)
class StoredObject:
    """Référence à un objet stocké."""

    bucket: str
    key: str


def _client() -> Any:
    """Client S3 pointant vers R2 (région `auto`, documentée par Cloudflare)."""
    if not settings.r2_account_id:
        raise RuntimeError("R2_ACCOUNT_ID manquant")
    if not settings.r2_access_key_id or not settings.r2_secret_access_key:
        raise RuntimeError("Identifiants R2 manquants")
    return boto3.client(
        "s3",
        endpoint_url=settings.r2_endpoint,
        aws_access_key_id=settings.r2_access_key_id,
        aws_secret_access_key=settings.r2_secret_access_key,
        region_name="auto",
        config=Config(signature_version="s3v4"),
    )


def object_key(prefix: str, name: str) -> str:
    """Composer une clé sans double slash."""
    return f"{prefix.strip('/')}/{name.lstrip('/')}" if prefix.strip("/") else name.lstrip("/")


def put_bytes(*, bucket: str, key: str, content: bytes, content_type: str) -> StoredObject:
    """Déposer un contenu binaire dans un bucket privé."""
    _client().put_object(Bucket=bucket, Key=key, Body=content, ContentType=content_type)
    return StoredObject(bucket=bucket, key=key)


def get_bytes(*, bucket: str, key: str) -> bytes:
    """Lire un objet privé (réservé aux scripts d'administration)."""
    response = _client().get_object(Bucket=bucket, Key=key)
    body = response["Body"]
    return bytes(body.read())


def list_keys(*, bucket: str, prefix: str) -> list[str]:
    """Lister toutes les clés d'un préfixe, avec pagination."""
    client = _client()
    keys: list[str] = []
    token: str | None = None
    while True:
        params: dict[str, Any] = {"Bucket": bucket, "Prefix": prefix}
        if token:
            params["ContinuationToken"] = token
        response = client.list_objects_v2(**params)
        keys.extend(item["Key"] for item in response.get("Contents", []) if "Key" in item)
        if not response.get("IsTruncated"):
            break
        suivant = response.get("NextContinuationToken")
        if not suivant:
            break
        token = str(suivant)
    return keys


def delete_keys(*, bucket: str, keys: list[str]) -> int:
    """Supprimer des objets par lots (API DeleteObjects supportée par R2)."""
    total = 0
    for lot in batched(keys, DELETE_BATCH):
        _client().delete_objects(
            Bucket=bucket,
            Delete={"Objects": [{"Key": key} for key in lot], "Quiet": True},
        )
        total += len(lot)
    return total


def presigned_get_url(*, bucket: str, key: str, expires_seconds: int = 600) -> str:
    """URL signée de courte durée (10 minutes au plus)."""
    seconds = min(max(expires_seconds, MIN_SIGNED_SECONDS), MAX_SIGNED_SECONDS)
    return str(
        _client().generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=seconds,
        )
    )


def upload_private_document(name: str, content: bytes, content_type: str) -> StoredObject:
    """Déposer un document privé (logo, pièce jointe sensible)."""
    return put_bytes(
        bucket=settings.r2_bucket_private,
        key=object_key(settings.r2_prefix_private, name),
        content=content,
        content_type=content_type,
    )


def upload_backup(name: str, content: bytes) -> StoredObject:
    """Déposer une sauvegarde chiffrée dans le préfixe backups."""
    return put_bytes(
        bucket=settings.r2_bucket_backups,
        key=object_key(settings.r2_prefix_backups, name),
        content=content,
        content_type="application/octet-stream",
    )


def prune_backups(*, keep_daily: int = 30, keep_monthly: int = 12) -> int:
    """Appliquer la rétention 30 quotidiennes + 12 mensuelles (section 16)."""
    prefix = object_key(settings.r2_prefix_backups, "")
    keys = list_keys(bucket=settings.r2_bucket_backups, prefix=prefix)

    quotidiennes = [key for key in keys if key.removeprefix(prefix).startswith("daily-")]
    mensuelles = [key for key in keys if key.removeprefix(prefix).startswith("monthly-")]
    a_supprimer = sorted(quotidiennes, reverse=True)[max(keep_daily, 0) :]
    a_supprimer += sorted(mensuelles, reverse=True)[max(keep_monthly, 0) :]
    if not a_supprimer:
        return 0
    return delete_keys(bucket=settings.r2_bucket_backups, keys=a_supprimer)
