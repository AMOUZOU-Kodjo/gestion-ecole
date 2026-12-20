"""Configuration dérivée des services externes."""

import pytest

from app.core.config import Settings


def test_endpoint_r2_est_derive_du_compte() -> None:
    """L'URL S3 ne doit pas être recopiée à la main dans le code."""
    configuration = Settings(r2_account_id="compte-de-test")

    assert configuration.r2_endpoint == "https://compte-de-test.r2.cloudflarestorage.com"


def test_aucun_nom_de_bucket_n_est_invente(monkeypatch: pytest.MonkeyPatch) -> None:
    """Les noms de buckets viennent de l'environnement, pas de valeurs par défaut."""
    monkeypatch.delenv("R2_BUCKET_PRIVATE", raising=False)
    monkeypatch.delenv("R2_BUCKET_BACKUPS", raising=False)
    configuration = Settings(_env_file=None)

    assert configuration.r2_bucket_private == ""
    assert configuration.r2_bucket_backups == ""


def test_prefixes_r2_sont_stables(monkeypatch: pytest.MonkeyPatch) -> None:
    """Les préfixes sont conventionnels, pas laissés au hasard de l'environnement."""
    monkeypatch.delenv("R2_PREFIX_PRIVATE", raising=False)
    monkeypatch.delenv("R2_PREFIX_BACKUPS", raising=False)
    configuration = Settings(_env_file=None)

    assert configuration.r2_prefix_private == "recus/"
    assert configuration.r2_prefix_backups == "backups/"
