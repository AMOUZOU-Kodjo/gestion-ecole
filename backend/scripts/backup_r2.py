"""Sauvegardes chiffrées vers Cloudflare R2.

Le chiffrement `age` est fait en amont par le workflow GitHub Actions : ce
script ne manipule que des octets déjà chiffrés et jamais de secret en clair.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from pathlib import Path

from app.core.config import settings
from app.integrations import storage
from app.integrations.storage import StoredObject

DEFAULT_KEEP_DAILY = 30
DEFAULT_KEEP_MONTHLY = 12


def daily_name(now: datetime) -> str:
    """Nom triable par date pour une sauvegarde quotidienne."""
    return f"daily-{now:%Y%m%dT%H%M%SZ}.dump.age"


def monthly_name(now: datetime) -> str:
    """Nom mensuel : écrasé à chaque exécution du mois courant."""
    return f"monthly-{now:%Y-%m}.dump.age"


def upload(
    file_path: Path | str,
    *,
    now: datetime | None = None,
    keep_daily: int = DEFAULT_KEEP_DAILY,
    keep_monthly: int = DEFAULT_KEEP_MONTHLY,
) -> tuple[StoredObject, StoredObject, int]:
    """Déposer la sauvegarde du jour et du mois, puis appliquer la rétention."""
    instant = now or datetime.now(UTC)
    contenu = Path(file_path).read_bytes()
    if not contenu:
        raise SystemExit("La sauvegarde chiffrée est vide")

    quotidienne = storage.upload_backup(daily_name(instant), contenu)
    mensuelle = storage.upload_backup(monthly_name(instant), contenu)
    supprimees = storage.prune_backups(keep_daily=keep_daily, keep_monthly=keep_monthly)
    return quotidienne, mensuelle, supprimees


def download(key: str, output: Path | str) -> Path:
    """Télécharger une sauvegarde chiffrée pour une restauration manuelle."""
    cle = (
        key
        if key.startswith(f"{settings.r2_prefix_backups.strip('/')}/")
        else storage.object_key(settings.r2_prefix_backups, key)
    )
    contenu = storage.get_bytes(bucket=settings.r2_bucket_backups, key=cle)
    destination = Path(output)
    destination.write_bytes(contenu)
    return destination


def main() -> None:
    """Point d'entrée `python -m scripts.backup_r2`."""
    parser = argparse.ArgumentParser(description="Sauvegardes R2 chiffrées")
    commandes = parser.add_subparsers(dest="command", required=True)

    envoi = commandes.add_parser("upload", help="Déposer une sauvegarde chiffrée")
    envoi.add_argument("file", type=Path)
    envoi.add_argument("--keep-daily", type=int, default=DEFAULT_KEEP_DAILY)
    envoi.add_argument("--keep-monthly", type=int, default=DEFAULT_KEEP_MONTHLY)

    retrait = commandes.add_parser("download", help="Récupérer une sauvegarde chiffrée")
    retrait.add_argument("key", help="Nom d'objet ou clé complète")
    retrait.add_argument("output", type=Path)

    args = parser.parse_args()
    if args.command == "upload":
        quotidienne, mensuelle, supprimees = upload(
            args.file, keep_daily=args.keep_daily, keep_monthly=args.keep_monthly
        )
        print(f"Quotidienne : {quotidienne.key}")
        print(f"Mensuelle : {mensuelle.key}")
        print(f"Anciennes sauvegardes supprimées : {supprimees}")
        return

    chemin = download(args.key, args.output)
    print(f"Sauvegarde téléchargée : {chemin}")


if __name__ == "__main__":
    main()
