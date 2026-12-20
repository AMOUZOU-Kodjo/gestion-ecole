"""Structure scolaire : années, niveaux et classes."""

from datetime import date
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from tests.factories import make_school, make_user
from tests.helpers import auth_headers


def test_directeur_et_secretaire_creent_une_annee(client: TestClient, db_session: Session) -> None:
    """La gestion de la structure est limitée au directeur et à la secrétaire."""
    ecole = make_school(db_session)
    acteurs = (
        (Role.DIRECTOR, 201),
        (Role.SECRETARY, 201),
        (Role.ACCOUNTANT, 403),
        (Role.TEACHER, 403),
    )
    for role, attendu in acteurs:
        acteur = make_user(db_session, ecole, role)
        reponse = client.post(
            "/api/v1/academic-years",
            headers=auth_headers(acteur),
            json={
                "label": f"2026-2027-{uuid4().hex[:6]}",
                "start_date": "2026-09-01",
                "end_date": "2027-06-30",
                "is_current": False,
            },
        )
        assert reponse.status_code == attendu


def test_classe_rattachee_a_une_annee_et_un_niveau(client: TestClient, db_session: Session) -> None:
    """Les filtres de liste reposent sur l'école du jeton."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    entetes = auth_headers(directeur)

    annee = client.post(
        "/api/v1/academic-years",
        headers=entetes,
        json={
            "label": f"2026-2027-{uuid4().hex[:6]}",
            "start_date": "2026-09-01",
            "end_date": "2027-06-30",
        },
    ).json()
    niveau = client.post(
        "/api/v1/levels", headers=entetes, json={"name": f"CE2-{uuid4().hex[:6]}", "position": 3}
    ).json()
    classe = client.post(
        "/api/v1/classrooms",
        headers=entetes,
        json={
            "academic_year_id": annee["id"],
            "level_id": niveau["id"],
            "name": "A",
            "capacity": 25,
        },
    )

    assert classe.status_code == 201
    liste = client.get(
        f"/api/v1/classrooms?academic_year_id={annee['id']}&level_id={niveau['id']}",
        headers=entetes,
    )
    assert liste.json()["total"] == 1


def test_cloture_d_annee_est_logique(client: TestClient, db_session: Session) -> None:
    """Une année fermée n'est plus courante et garde ses données."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    entetes = auth_headers(secretaire)
    annee = client.post(
        "/api/v1/academic-years",
        headers=entetes,
        json={
            "label": f"2026-2027-{uuid4().hex[:6]}",
            "start_date": "2026-09-01",
            "end_date": "2027-06-30",
            "is_current": True,
        },
    ).json()

    reponse = client.post(f"/api/v1/academic-years/{annee['id']}/close", headers=entetes)

    assert reponse.status_code == 200
    assert reponse.json()["closed_at"] is not None
    assert reponse.json()["is_current"] is False
    assert date.fromisoformat(annee["start_date"]).year == 2026
