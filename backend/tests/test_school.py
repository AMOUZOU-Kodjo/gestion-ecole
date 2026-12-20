"""Création et configuration des écoles, avec audit."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.models.audit_log import AuditLog
from tests.factories import make_school, make_user
from tests.helpers import auth_headers


def test_super_admin_cree_et_liste_les_ecoles(client: TestClient, db_session: Session) -> None:
    """Création et pagination des écoles."""
    admin = make_user(db_session, None, Role.SUPER_ADMIN)

    creation = client.post(
        "/api/v1/schools",
        headers=auth_headers(admin),
        json={"name": "École Pilote", "receipt_header": "École Pilote — Lomé"},
    )
    assert creation.status_code == 201
    assert creation.json()["name"] == "École Pilote"

    liste = client.get("/api/v1/schools?page=1&page_size=10", headers=auth_headers(admin))
    assert liste.status_code == 200
    assert liste.json()["total"] == 1
    assert db_session.query(AuditLog).filter_by(action="SCHOOL_CREATED").count() == 1


def test_directeur_modifie_le_profil_de_son_ecole(client: TestClient, db_session: Session) -> None:
    """La modification est journalisée avec les valeurs avant et après."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    entetes = auth_headers(directeur)

    lecture = client.get("/api/v1/school", headers=entetes)
    assert lecture.status_code == 200
    assert lecture.json()["id"] == str(ecole.id)

    modification = client.patch(
        "/api/v1/school",
        headers=entetes,
        json={"receipt_header": "Mention personnalisée"},
    )
    assert modification.status_code == 200
    assert modification.json()["receipt_header"] == "Mention personnalisée"

    journal = db_session.query(AuditLog).filter_by(action="SCHOOL_UPDATED").one()
    assert journal.before["receipt_header"] is None
    assert journal.after["receipt_header"] == "Mention personnalisée"
    assert journal.school_id == ecole.id


def test_super_admin_n_a_pas_decole_courante(client: TestClient, db_session: Session) -> None:
    """Le super-admin ne consulte pas les données d'une école sans autorisation."""
    admin = make_user(db_session, None, Role.SUPER_ADMIN)

    assert client.get("/api/v1/school", headers=auth_headers(admin)).status_code == 403
