"""Mouvements de caisse hors scolarité (Lot 1)."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from tests.factories import make_school, make_user


def _headers(client: TestClient, identifiant: str, mot_de_passe: str) -> dict[str, str]:
    connexion = client.post(
        "/api/v1/auth/login", json={"identifier": identifiant, "password": mot_de_passe}
    )
    assert connexion.status_code == 200, connexion.text
    return {"Authorization": f"Bearer {connexion.json()['access_token']}"}


def test_cash_entry_crud_resume_et_export(client: TestClient, db_session: Session) -> None:
    school = make_school(db_session)
    comptable = make_user(db_session, school, Role.ACCOUNTANT)
    db_session.commit()
    headers = _headers(client, comptable.email, "motdepasse123")

    create = client.post(
        "/api/v1/cash-entries",
        json={
            "direction": "out",
            "amount": 5000,
            "category": "Fournitures",
            "reason": "Achat craie",
            "note": "test",
        },
        headers=headers,
    )
    assert create.status_code == 201, create.text
    body = create.json()
    assert body["direction"] == "out"
    assert body["amount"] == 5000
    assert body["category"] == "Fournitures"

    create_in = client.post(
        "/api/v1/cash-entries",
        json={"direction": "in", "amount": 12000, "category": "Don", "reason": "Don parent"},
        headers=headers,
    )
    assert create_in.status_code == 201, create_in.text

    listing = client.get("/api/v1/cash-entries", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 2

    summary = client.get("/api/v1/cash-entries/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json() == {"total_in": 12000, "total_out": 5000, "balance": 7000}

    export = client.get("/api/v1/cash-entries/export?format=csv", headers=headers)
    assert export.status_code == 200
    assert "Achat craie" in export.content.decode("utf-8-sig")
