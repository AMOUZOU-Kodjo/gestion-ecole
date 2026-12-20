"""Parents : création, fratrie et liaison avec les élèves."""

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from tests.factories import (
    make_academic_year,
    make_classroom,
    make_level,
    make_school,
    make_user,
)
from tests.helpers import auth_headers


def test_un_parent_peut_etre_lie_a_plusieurs_eleves(
    client: TestClient, db_session: Session
) -> None:
    """F3.2 : la fratrie partage le même parent."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))
    entetes = auth_headers(secretaire)
    suffix = uuid4().hex[:6]
    parent = client.post(
        "/api/v1/guardians",
        headers=entetes,
        json={"full_name": "Parent Fratrie", "phone": f"90{suffix[:7]}", "is_whatsapp": True},
    ).json()

    for prenom in ("Aminata", "Kodjo"):
        eleve = client.post(
            "/api/v1/students",
            headers=entetes,
            json={
                "academic_year_id": str(annee.id),
                "classroom_id": str(classe.id),
                "last_name": "Fratrie",
                "first_name": prenom,
            },
        ).json()
        lien = client.post(
            f"/api/v1/students/{eleve['id']}/guardians",
            headers=entetes,
            json={"guardian_id": parent["id"], "relationship": "père", "is_primary": True},
        )
        assert lien.status_code == 201

    liste = client.get("/api/v1/guardians", headers=entetes)
    assert liste.json()["total"] == 1


def test_un_seul_parent_principal_par_eleve(client: TestClient, db_session: Session) -> None:
    """Promouvoir un parent principal dépromotionne l'ancien."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))
    entetes = auth_headers(secretaire)
    eleve = client.post(
        "/api/v1/students",
        headers=entetes,
        json={
            "academic_year_id": str(annee.id),
            "classroom_id": str(classe.id),
            "last_name": "Principal",
            "first_name": "Test",
        },
    ).json()
    premier = client.post(
        "/api/v1/guardians",
        headers=entetes,
        json={"full_name": "Premier", "phone": "90111111"},
    ).json()
    second = client.post(
        "/api/v1/guardians",
        headers=entetes,
        json={"full_name": "Second", "phone": "90222222"},
    ).json()

    client.post(
        f"/api/v1/students/{eleve['id']}/guardians",
        headers=entetes,
        json={"guardian_id": premier["id"], "is_primary": True},
    )
    client.post(
        f"/api/v1/students/{eleve['id']}/guardians",
        headers=entetes,
        json={"guardian_id": second["id"], "is_primary": True},
    )

    liens = client.get(f"/api/v1/students/{eleve['id']}/guardians", headers=entetes).json()
    principaux = [lien for lien in liens["items"] if lien["is_primary"]]
    assert len(principaux) == 1
    assert principaux[0]["guardian_id"] == second["id"]


def test_deliage_sans_suppression_du_parent(client: TestClient, db_session: Session) -> None:
    """Délier ne supprime ni le parent ni l'élève."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))
    entetes = auth_headers(secretaire)
    eleve = client.post(
        "/api/v1/students",
        headers=entetes,
        json={
            "academic_year_id": str(annee.id),
            "classroom_id": str(classe.id),
            "last_name": "Deliage",
            "first_name": "Test",
        },
    ).json()
    parent = client.post(
        "/api/v1/guardians", headers=entetes, json={"full_name": "À délier", "phone": "90333333"}
    ).json()
    client.post(
        f"/api/v1/students/{eleve['id']}/guardians",
        headers=entetes,
        json={"guardian_id": parent["id"]},
    )

    reponse = client.delete(
        f"/api/v1/students/{eleve['id']}/guardians/{parent['id']}", headers=entetes
    )

    assert reponse.status_code == 204
    assert client.get("/api/v1/guardians", headers=entetes).json()["total"] == 1
