"""Création, modification et désactivation des utilisateurs."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.models.user import User
from tests.factories import MOT_DE_PASSE, make_school, make_user
from tests.helpers import auth_headers


def test_directeur_cree_un_enseignant_et_un_parent(client: TestClient, db_session: Session) -> None:
    """Les rôles des phases 2 et 3 sont déjà acceptés (D006)."""
    directeur = make_user(db_session, make_school(db_session), Role.DIRECTOR)

    for role in (Role.TEACHER, Role.PARENT):
        reponse = client.post(
            "/api/v1/users",
            headers=auth_headers(directeur),
            json={
                "full_name": f"Compte {role.value}",
                "email": f"{role.value}@exemple.tg",
                "password": MOT_DE_PASSE,
                "role": role.value,
            },
        )
        assert reponse.status_code == 201
        assert reponse.json()["role"] == role.value
        assert "password_hash" not in reponse.json()


def test_desactivation_sans_suppression_physique(client: TestClient, db_session: Session) -> None:
    """Un compte désactivé reste en base et ne peut plus se connecter."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    comptable = make_user(db_session, ecole, Role.ACCOUNTANT, email="comptable@ecole.tg")

    reponse = client.delete(f"/api/v1/users/{comptable.id}", headers=auth_headers(directeur))
    assert reponse.status_code == 204

    db_session.expire_all()
    assert db_session.get(User, comptable.id) is not None
    assert db_session.get(User, comptable.id).is_active is False
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"identifier": "comptable@ecole.tg", "password": MOT_DE_PASSE},
        ).status_code
        == 401
    )


def test_email_duplique_renvoie_409(client: TestClient, db_session: Session) -> None:
    """La contrainte d'unicité est traduite en erreur API lisible."""
    directeur = make_user(db_session, make_school(db_session), Role.DIRECTOR)
    payload = {
        "full_name": "Doublon",
        "email": directeur.email,
        "password": MOT_DE_PASSE,
        "role": "secretary",
    }

    reponse = client.post("/api/v1/users", headers=auth_headers(directeur), json=payload)

    assert reponse.status_code == 409
    assert reponse.json()["error"]["code"] == "USER_EXISTS"
