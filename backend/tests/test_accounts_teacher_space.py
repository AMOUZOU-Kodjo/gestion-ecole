"""Comptes auto élève/parent, import Excel et espaces élève/enseignant (D051)."""

from io import BytesIO
from typing import Any

from fastapi.testclient import TestClient
from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.models.user import User
from tests.factories import (
    make_academic_year,
    make_classroom,
    make_level,
    make_school,
    make_user,
)
from tests.helpers import auth_headers

ENTETES = ("last_name", "first_name", "birth_date", "sex", "classroom", "status")


def _xlsx(*lignes: tuple[str, ...]) -> dict[str, Any]:
    wb = Workbook()
    ws = wb.active
    ws.append(ENTETES)
    for ligne in lignes:
        ws.append(ligne)
    tampon = BytesIO()
    wb.save(tampon)
    return {
        "files": {
            "fichier": (
                "eleves.xlsx",
                tampon.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        }
    }


def test_import_xlsx_et_compte_eleve_auto(client: TestClient, db_session: Session) -> None:
    """Import Excel crée les élèves, un compte par élève, et connexion par matricule."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    make_classroom(db_session, ecole, annee, make_level(db_session, ecole), name="CE2-A")
    entetes = auth_headers(secretaire)

    simulation = client.post(
        "/api/v1/students/import?dry_run=true",
        headers=entetes,
        **_xlsx(("MENSAH", "Afi", "2015-04-02", "F", "CE2-A", "enrolled")),
    )
    assert simulation.status_code == 200
    assert simulation.json()["created"] == 0
    assert simulation.json()["lines"][0]["matricule"] == "2026-0001"

    reponse = client.post(
        "/api/v1/students/import",
        headers=entetes,
        **_xlsx(("MENSAH", "Afi", "2015-04-02", "F", "CE2-A", "enrolled")),
    )
    assert reponse.status_code == 200
    rapport = reponse.json()
    assert rapport["created"] == 1
    assert rapport["accounts"] == [
        {
            "matricule": "2026-0001",
            "name": "MENSAH Afi",
            "username": "2026-0001",
            "password": "MENSAH2026-0001",
        }
    ]

    connexion = client.post(
        "/api/v1/auth/login",
        json={"identifier": "2026-0001", "password": "MENSAH2026-0001"},
    )
    assert connexion.status_code == 200
    portail = client.get(
        "/api/v1/portal/me",
        headers={"Authorization": f"Bearer {connexion.json()['access_token']}"},
    )
    assert portail.status_code == 200
    assert [s["matricule"] for s in portail.json()["students"]] == ["2026-0001"]


def test_creation_eleve_cree_compte_et_portail_eleve(
    client: TestClient, db_session: Session
) -> None:
    """Compte élève créé à l'ajout : accès à son dossier, refus d'un autre élève."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))

    cree = client.post(
        "/api/v1/students",
        headers=auth_headers(secretaire),
        json={
            "academic_year_id": str(annee.id),
            "classroom_id": str(classe.id),
            "last_name": "KODJO",
            "first_name": "Ama",
        },
    )
    assert cree.status_code == 201
    compte = cree.json()["account"]
    assert compte["username"] == cree.json()["matricule"]
    assert compte["password"] == f"KODJO{cree.json()['matricule']}"

    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": compte["username"], "password": compte["password"]},
    )
    assert login.status_code == 200
    entetes_eleve = {"Authorization": f"Bearer {login.json()['access_token']}"}
    portail = client.get("/api/v1/portal/me", headers=entetes_eleve)
    assert portail.status_code == 200
    assert [s["matricule"] for s in portail.json()["students"]] == [cree.json()["matricule"]]

    autre = client.post(
        "/api/v1/students",
        headers=auth_headers(secretaire),
        json={
            "academic_year_id": str(annee.id),
            "classroom_id": str(classe.id),
            "last_name": "DOE",
            "first_name": "Jean",
        },
    ).json()
    pdf = client.get(
        f"/api/v1/portal/students/{autre['id']}/report-card.pdf?term_id={autre['id']}",
        headers=entetes_eleve,
    )
    assert pdf.status_code == 403


def test_un_compte_parent_pour_tous_les_enfants(client: TestClient, db_session: Session) -> None:
    """1 parent = 1 compte (téléphone), créé à la liaison et réutilisé pour la fratrie."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))
    entetes = auth_headers(secretaire)

    parent = client.post(
        "/api/v1/guardians",
        headers=entetes,
        json={"full_name": "Parent Fratrie", "phone": "90123456", "is_whatsapp": True},
    ).json()

    identifiants = []
    for prenom in ("Afi", "Kodjo"):
        eleve = client.post(
            "/api/v1/students",
            headers=entetes,
            json={
                "academic_year_id": str(annee.id),
                "classroom_id": str(classe.id),
                "last_name": "FRATRIE",
                "first_name": prenom,
            },
        ).json()
        lien = client.post(
            f"/api/v1/students/{eleve['id']}/guardians",
            headers=entetes,
            json={"guardian_id": parent["id"], "is_primary": True},
        )
        assert lien.status_code == 201
        identifiants.append(lien.json()["account"])

    assert identifiants[0] is not None
    assert identifiants[1] is None
    comptes_parent = db_session.scalars(
        select(User).where(User.school_id == ecole.id, User.role == Role.PARENT)
    ).all()
    assert len(comptes_parent) == 1
    assert comptes_parent[0].phone == "90123456"

    login = client.post(
        "/api/v1/auth/login",
        json={"identifier": "90123456", "password": identifiants[0]["password"]},
    )
    assert login.status_code == 200
    portail = client.get(
        "/api/v1/portal/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert portail.status_code == 200
    assert len(portail.json()["students"]) == 2


def test_espace_enseignant_profil_emploi_du_temps_et_rh(
    client: TestClient, db_session: Session
) -> None:
    """L'enseignant gère son profil et lit ses paiements (saisie directeur/comptable)."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    enseignant = make_user(db_session, ecole, Role.TEACHER)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))

    # Profil RH saisi par le directeur, lecture seule pour l'enseignant (D051).
    refus_profil = client.put(
        f"/api/v1/teachers/{enseignant.id}/profile",
        headers=auth_headers(enseignant),
        json={"education_level": "Master", "diplomas": "CAPES"},
    )
    assert refus_profil.status_code == 403

    profil = client.put(
        f"/api/v1/teachers/{enseignant.id}/profile",
        headers=auth_headers(directeur),
        json={"education_level": "Master", "diplomas": "CAPES"},
    )
    assert profil.status_code == 200

    emploi = client.post(
        "/api/v1/timetable",
        headers=auth_headers(directeur),
        json={
            "academic_year_id": str(annee.id),
            "classroom_id": str(classe.id),
            "teacher_user_id": str(enseignant.id),
            "weekday": 0,
            "start_time": "08:00",
            "end_time": "09:00",
        },
    )
    assert emploi.status_code == 200

    paiement = client.post(
        "/api/v1/teachers/payments",
        headers=auth_headers(directeur),
        json={
            "user_id": str(enseignant.id),
            "amount": "50000.00",
            "kind": "transfer",
            "reference": "VIR-1",
        },
    )
    assert paiement.status_code == 200

    refus = client.post(
        "/api/v1/teachers/payments",
        headers=auth_headers(enseignant),
        json={"user_id": str(enseignant.id), "amount": "1000.00", "kind": "received"},
    )
    assert refus.status_code == 403

    espace = client.get("/api/v1/teachers/me", headers=auth_headers(enseignant))
    assert espace.status_code == 200
    corps = espace.json()
    assert corps["profile"] == {"education_level": "Master", "diplomas": "CAPES", "notes": None}
    assert len(corps["timetable"]) == 1
    assert corps["timetable"][0]["classroom"] == classe.name
    assert len(corps["payments"]) == 1
    assert corps["payments"][0]["reference"] == "VIR-1"
