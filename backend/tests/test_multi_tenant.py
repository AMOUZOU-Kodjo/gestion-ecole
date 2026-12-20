"""Isolation stricte entre écoles."""

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from tests.factories import make_school, make_user
from tests.helpers import auth_headers


def test_ressource_d_une_autre_ecole_renvoie_404(client: TestClient, db_session: Session) -> None:
    """Aucune lecture, modification ou suppression inter-écoles."""
    ecole_a = make_school(db_session, "École A")
    ecole_b = make_school(db_session, "École B")
    directeur_a = make_user(db_session, ecole_a, Role.DIRECTOR)
    secretariat_b = make_user(db_session, ecole_b, Role.SECRETARY)

    entetes = auth_headers(directeur_a)
    assert client.get(f"/api/v1/users/{secretariat_b.id}", headers=entetes).status_code == 404
    assert (
        client.patch(
            f"/api/v1/users/{secretariat_b.id}",
            json={"full_name": "Modifié depuis A"},
            headers=entetes,
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/users/{secretariat_b.id}", headers=entetes).status_code == 404


def test_liste_des_utilisateurs_est_filtree_par_ecole(
    client: TestClient, db_session: Session
) -> None:
    """La liste ne contient que les utilisateurs de l'école du jeton."""
    ecole_a = make_school(db_session, "École A")
    ecole_b = make_school(db_session, "École B")
    directeur_a = make_user(db_session, ecole_a, Role.DIRECTOR)
    make_user(db_session, ecole_b, Role.ACCOUNTANT)
    make_user(db_session, ecole_a, Role.SECRETARY)

    reponse = client.get("/api/v1/users", headers=auth_headers(directeur_a))
    corps = reponse.json()

    assert reponse.status_code == 200
    assert corps["total"] == 2
    assert {element["school_id"] for element in corps["items"]} == {str(ecole_a.id)}


def test_school_id_envoye_dans_le_corps_est_refuse(client: TestClient, db_session: Session) -> None:
    """Le school_id vient toujours du jeton, jamais de la requête."""
    ecole_a = make_school(db_session, "École A")
    ecole_b = make_school(db_session, "École B")
    directeur_a = make_user(db_session, ecole_a, Role.DIRECTOR)

    reponse = client.post(
        "/api/v1/users",
        headers=auth_headers(directeur_a),
        json={
            "full_name": "Compileur",
            "email": f"intrus{uuid4().hex[:6]}@exemple.tg",
            "password": "motdepasse123",
            "role": "teacher",
            "school_id": str(ecole_b.id),
        },
    )

    assert reponse.status_code == 422
