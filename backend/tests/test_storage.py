"""Tests de l'interface R2, sans accès réseau."""

from io import BytesIO
from typing import Any

import pytest

from app.integrations import storage


class FakeClient:
    """Client S3 minimal, suffisant pour vérifier les appels."""

    def __init__(self, pages: list[dict[str, Any]] | None = None) -> None:
        self.pages = pages or []
        self.appels_liste: list[dict[str, Any]] = []
        self.appels_suppression: list[dict[str, Any]] = []
        self.appels_depot: list[dict[str, Any]] = []

    def put_object(self, **kwargs: Any) -> None:
        self.appels_depot.append(kwargs)

    def get_object(self, **kwargs: Any) -> dict[str, Any]:
        return {"Body": BytesIO(b"contenu-chiffre")}

    def list_objects_v2(self, **kwargs: Any) -> dict[str, Any]:
        self.appels_liste.append(kwargs)
        index = len(self.appels_liste) - 1
        return self.pages[index]

    def delete_objects(self, **kwargs: Any) -> None:
        self.appels_suppression.append(kwargs)

    def generate_presigned_url(self, operation: str, Params: dict[str, Any], ExpiresIn: int) -> str:
        return f"https://r2.example/{operation}?expires={ExpiresIn}&{Params['Key']}"


def test_object_key_normalise_les_separateurs() -> None:
    assert storage.object_key("backups/", "daily-1") == "backups/daily-1"
    assert storage.object_key("/backups/", "/daily-1") == "backups/daily-1"
    assert storage.object_key("", "daily-1") == "daily-1"


def test_put_et_get_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    client = FakeClient()
    monkeypatch.setattr(storage, "_client", lambda: client)

    objet = storage.put_bytes(
        bucket="prive", key="recus/recu.pdf", content=b"pdf", content_type="application/pdf"
    )

    assert objet == storage.StoredObject(bucket="prive", key="recus/recu.pdf")
    assert client.appels_depot[0]["ContentType"] == "application/pdf"
    assert client.appels_depot[0]["Body"] == b"pdf"
    assert storage.get_bytes(bucket="prive", key="recus/recu.pdf") == b"contenu-chiffre"


def test_url_signee_est_limitee_dans_le_temps(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(storage, "_client", lambda: FakeClient())

    courte = storage.presigned_get_url(bucket="prive", key="recu.pdf", expires_seconds=1)
    longue = storage.presigned_get_url(bucket="prive", key="recu.pdf", expires_seconds=9999)

    assert "expires=60" in courte
    assert "expires=600" in longue


def test_list_keys_suit_la_pagination(monkeypatch: pytest.MonkeyPatch) -> None:
    pages = [
        {
            "Contents": [{"Key": "backups/a"}, {"Key": "backups/b"}],
            "IsTruncated": True,
            "NextContinuationToken": "page-2",
        },
        {"Contents": [{"Key": "backups/c"}], "IsTruncated": False},
    ]
    client = FakeClient(pages)
    monkeypatch.setattr(storage, "_client", lambda: client)

    cles = storage.list_keys(bucket="backups", prefix="backups/")

    assert cles == ["backups/a", "backups/b", "backups/c"]
    assert client.appels_liste[1]["ContinuationToken"] == "page-2"


def test_delete_keys_par_lots(monkeypatch: pytest.MonkeyPatch) -> None:
    client = FakeClient()
    monkeypatch.setattr(storage, "_client", lambda: client)
    cles = [f"backups/{index:04d}" for index in range(storage.DELETE_BATCH + 1)]

    assert storage.delete_keys(bucket="backups", keys=cles) == storage.DELETE_BATCH + 1
    assert len(client.appels_suppression) == 2
    assert len(client.appels_suppression[0]["Delete"]["Objects"]) == storage.DELETE_BATCH
    assert len(client.appels_suppression[1]["Delete"]["Objects"]) == 1


def test_prune_backups_garde_les_plus_recentes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(storage.settings, "r2_bucket_backups", "backups")
    monkeypatch.setattr(storage.settings, "r2_prefix_backups", "backups/")
    cles = [
        "backups/daily-20261219T020000Z.dump.age",
        "backups/daily-20261220T020000Z.dump.age",
        "backups/daily-20261221T020000Z.dump.age",
        "backups/monthly-2026-11.dump.age",
        "backups/monthly-2026-12.dump.age",
        "backups/autre.txt",
    ]
    supprimees: list[str] = []
    monkeypatch.setattr(storage, "list_keys", lambda **_: cles)
    monkeypatch.setattr(
        storage,
        "delete_keys",
        lambda *, bucket, keys: supprimees.extend(keys) or len(keys),
    )

    assert storage.prune_backups(keep_daily=2, keep_monthly=1) == 2
    assert supprimees == [
        "backups/daily-20261219T020000Z.dump.age",
        "backups/monthly-2026-11.dump.age",
    ]
