"""Connexion, rafraîchissement, révocation et réinitialisation."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.models.audit_log import AuditLog
from app.models.user import User
from tests.factories import MOT_DE_PASSE, make_school, make_user
from tests.helpers import auth_headers


def test_connexion_par_email_ecrit_un_audit(client: TestClient, db_session: Session) -> None:
    """Une connexion réussie pose le cookie et journalise l'action."""
    school = make_school(db_session)
    user = make_user(db_session, school, Role.DIRECTOR, email="directeur@ecole.tg")

    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "directeur@ecole.tg", "password": MOT_DE_PASSE},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert "refresh_token" in response.cookies
    assert db_session.get(User, user.id).last_login_at is not None
    assert db_session.query(AuditLog).filter_by(action="LOGIN").count() == 1


def test_connexion_par_telephone(client: TestClient, db_session: Session) -> None:
    """Le téléphone est un identifiant de connexion."""
    school = make_school(db_session)
    make_user(db_session, school, Role.ACCOUNTANT, phone="90123456")

    response = client.post(
        "/api/v1/auth/login",
        json={"identifier": "90123456", "password": MOT_DE_PASSE},
    )

    assert response.status_code == 200


def test_mauvais_identifiants_puis_blocage(client: TestClient, db_session: Session) -> None:
    """Les échecs sont comptés par IP et identifiant."""
    school = make_school(db_session)
    make_user(db_session, school, Role.DIRECTOR, email="directeur@ecole.tg")

    for _ in range(5):
        response = client.post(
            "/api/v1/auth/login",
            json={"identifier": "directeur@ecole.tg", "password": "mauvais-mot-de-passe"},
        )
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"

    bloque = client.post(
        "/api/v1/auth/login",
        json={"identifier": "directeur@ecole.tg", "password": MOT_DE_PASSE},
    )
    assert bloque.status_code == 429
    assert bloque.json()["error"]["code"] == "TOO_MANY_ATTEMPTS"


def test_me_renvoie_le_profil_sans_mot_de_passe(client: TestClient, db_session: Session) -> None:
    """Le jeton suffit pour lire son propre profil."""
    user = make_user(db_session, make_school(db_session), Role.SECRETARY)

    response = client.get("/api/v1/me", headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json()["role"] == "secretary"
    assert "password_hash" not in response.json()


def test_rotation_du_jeton_de_rafraichissement(client: TestClient, db_session: Session) -> None:
    """Un jeton de rafraîchissement ne peut servir qu'une fois."""
    user = make_user(db_session, make_school(db_session), Role.DIRECTOR)
    connexion = client.post(
        "/api/v1/auth/login",
        json={"identifier": user.email, "password": MOT_DE_PASSE},
    )
    ancien = connexion.cookies.get("refresh_token")
    assert ancien
    client.cookies.clear()

    premier = client.post("/api/v1/auth/refresh", cookies={"refresh_token": ancien})
    assert premier.status_code == 200
    nouveau = premier.cookies.get("refresh_token")
    assert nouveau and nouveau != ancien

    reutilisation = client.post("/api/v1/auth/refresh", cookies={"refresh_token": ancien})
    assert reutilisation.status_code == 401

    valide = client.post("/api/v1/auth/refresh", cookies={"refresh_token": nouveau})
    assert valide.status_code == 200


def test_deconnexion_revoque_le_rafraichissement(client: TestClient, db_session: Session) -> None:
    """Après logout, l'ancien cookie ne permet plus de se rafraîchir."""
    user = make_user(db_session, make_school(db_session), Role.DIRECTOR)
    connexion = client.post(
        "/api/v1/auth/login",
        json={"identifier": user.email, "password": MOT_DE_PASSE},
    )
    jeton = connexion.cookies.get("refresh_token")
    assert jeton
    client.cookies.clear()

    deconnexion = client.post(
        "/api/v1/auth/logout",
        headers=auth_headers(user),
        cookies={"refresh_token": jeton},
    )
    assert deconnexion.status_code == 200

    assert client.post("/api/v1/auth/refresh", cookies={"refresh_token": jeton}).status_code == 401


def test_reinitialisation_du_mot_de_passe(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Le lien reçu par e-mail permet de changer le mot de passe une seule fois."""
    envoyer: list[tuple[str, str]] = []

    def faux_envoi(destinataire: str, jeton: str) -> None:
        envoyer.append((destinataire, jeton))

    monkeypatch.setattr("app.api.v1.auth.send_password_reset", faux_envoi)
    user = make_user(db_session, make_school(db_session), Role.DIRECTOR)

    demande = client.post("/api/v1/auth/password/forgot", json={"identifier": user.email})
    assert demande.status_code == 202
    assert len(envoyer) == 1
    jeton = envoyer[0][1]

    reinitialisation = client.post(
        "/api/v1/auth/password/reset",
        json={"token": jeton, "new_password": "nouveaumotpasse123"},
    )
    assert reinitialisation.status_code == 200

    assert (
        client.post(
            "/api/v1/auth/login",
            json={"identifier": user.email, "password": "nouveaumotpasse123"},
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/auth/password/reset",
            json={"token": jeton, "new_password": "autremotpasse123"},
        ).status_code
        == 400
    )


def test_mot_de_passe_oublie_ne_revele_pas_le_compte(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Un identifiant inconnu renvoie la même réponse, sans e-mail."""
    envoyer: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "app.api.v1.auth.send_password_reset",
        lambda destinataire, jeton: envoyer.append((destinataire, jeton)),
    )

    response = client.post(
        "/api/v1/auth/password/forgot", json={"identifier": "inconnu@exemple.tg"}
    )

    assert response.status_code == 202
    assert envoyer == []
