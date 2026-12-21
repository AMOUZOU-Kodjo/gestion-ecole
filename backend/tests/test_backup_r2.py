"""Tests du script de sauvegarde R2, sans réseau."""

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from app.integrations.storage import StoredObject
from scripts import backup_r2


def test_noms_de_sauvegarde_triables() -> None:
    now = datetime(2026, 12, 21, 2, 3, 4, tzinfo=UTC)

    assert backup_r2.daily_name(now) == "daily-20261221T020304Z.dump.age"
    assert backup_r2.monthly_name(now) == "monthly-2026-12.dump.age"


def test_upload_depose_quotidienne_et_mensuelle(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    fichier = tmp_path / "backup.dump.age"
    fichier.write_bytes(b"contenu-chiffre")
    appels: list[tuple[str, bytes]] = []
    maintenant = datetime(2026, 12, 21, 2, 3, 4, tzinfo=UTC)

    def faux_upload(name: str, content: bytes) -> StoredObject:
        appels.append((name, content))
        return StoredObject(bucket="backups", key=f"backups/{name}")

    monkeypatch.setattr(backup_r2.storage, "upload_backup", faux_upload)
    monkeypatch.setattr(backup_r2.storage, "prune_backups", lambda **_: 4)

    quotidienne, mensuelle, supprimees = backup_r2.upload(
        fichier, now=maintenant, keep_daily=30, keep_monthly=12
    )

    assert [nom for nom, _ in appels] == [
        "daily-20261221T020304Z.dump.age",
        "monthly-2026-12.dump.age",
    ]
    assert all(contenu == b"contenu-chiffre" for _, contenu in appels)
    assert quotidienne.key.startswith("backups/daily-")
    assert mensuelle.key.startswith("backups/monthly-")
    assert supprimees == 4


def test_upload_refuse_un_fichier_vide(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    fichier = tmp_path / "vide.age"
    fichier.write_bytes(b"")
    monkeypatch.setattr(
        backup_r2.storage,
        "upload_backup",
        lambda name, content: pytest.fail("Aucun envoi attendu"),
    )

    with pytest.raises(SystemExit):
        backup_r2.upload(fichier)


def test_download_ajoute_le_prefixe_et_ecrit_le_fichier(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(backup_r2.settings, "r2_prefix_backups", "backups/")
    monkeypatch.setattr(backup_r2.settings, "r2_bucket_backups", "backups")
    appels: list[dict[str, Any]] = []

    def faux_get(*, bucket: str, key: str) -> bytes:
        appels.append({"bucket": bucket, "key": key})
        return b"age-encrypted"

    monkeypatch.setattr(backup_r2.storage, "get_bytes", faux_get)
    destination = tmp_path / "telecharge.age"

    chemin = backup_r2.download("daily-20261221T020304Z.dump.age", destination)

    assert chemin.read_bytes() == b"age-encrypted"
    assert appels == [{"bucket": "backups", "key": "backups/daily-20261221T020304Z.dump.age"}]
