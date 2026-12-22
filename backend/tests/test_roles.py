"""Tous les rôles sont modélisés ; les routes restent protégées par rôle."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import ROLE_VALUES, Role
from tests.factories import make_school, make_user
from tests.helpers import auth_headers


def test_les_sept_roles_sont_connus() -> None:
    """Décisions D006 et D051 : aucun rôle n'est différé à une phase ultérieure."""
    assert {
        "super_admin",
        "director",
        "accountant",
        "secretary",
        "teacher",
        "parent",
        "student",
    } == ROLE_VALUES


def test_creation_d_ecole_reservee_au_super_admin(client: TestClient, db_session: Session) -> None:
    """Le directeur ne peut pas créer une école."""
    admin = make_user(db_session, None, Role.SUPER_ADMIN)
    directeur = make_user(db_session, make_school(db_session), Role.DIRECTOR)
    payload = {"name": "École Pilote"}

    assert (
        client.post("/api/v1/schools", json=payload, headers=auth_headers(admin)).status_code == 201
    )
    assert (
        client.post("/api/v1/schools", json=payload, headers=auth_headers(directeur)).status_code
        == 403
    )


def test_creation_d_utilisateur_reservee_au_directeur(
    client: TestClient, db_session: Session
) -> None:
    """Les cinq autres rôles sont refusés sur la gestion des utilisateurs."""
    ecole = make_school(db_session)
    payload = {
        "full_name": "Nouveau compte",
        "email": "nouveau-compte@exemple.tg",
        "password": "motdepasse123",
        "role": "accountant",
    }

    for role in (Role.DIRECTOR, Role.ACCOUNTANT, Role.SECRETARY, Role.TEACHER, Role.PARENT):
        acteur = make_user(db_session, ecole, role)
        reponse = client.post("/api/v1/users", json=payload, headers=auth_headers(acteur))
        assert reponse.status_code == (201 if role is Role.DIRECTOR else 403)

    super_admin = make_user(db_session, None, Role.SUPER_ADMIN)
    assert (
        client.post("/api/v1/users", json=payload, headers=auth_headers(super_admin)).status_code
        == 403
    )


def test_tous_les_roles_d_ecole_lisent_le_profil_de_lecole(
    client: TestClient, db_session: Session
) -> None:
    """Un enseignant et un parent peuvent consulter l'école, mais pas la modifier."""
    ecole = make_school(db_session)
    for role in (
        Role.DIRECTOR,
        Role.ACCOUNTANT,
        Role.SECRETARY,
        Role.TEACHER,
        Role.PARENT,
        Role.STUDENT,
    ):
        acteur = make_user(db_session, ecole, role)
        assert client.get("/api/v1/school", headers=auth_headers(acteur)).status_code == 200
        assert client.patch(
            "/api/v1/school",
            json={"address": "Modifiée"},
            headers=auth_headers(acteur),
        ).status_code == (200 if role is Role.DIRECTOR else 403)


def test_health_db_est_reserve_au_super_admin(client: TestClient, db_session: Session) -> None:
    """La route qui touche à la base exige le rôle super_admin."""
    directeur = make_user(db_session, make_school(db_session), Role.DIRECTOR)
    admin = make_user(db_session, None, Role.SUPER_ADMIN)

    assert client.get("/health/db").status_code == 401
    assert client.get("/health/db", headers=auth_headers(directeur)).status_code == 403
    assert client.get("/health/db", headers=auth_headers(admin)).status_code == 200
