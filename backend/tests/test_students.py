"""Élèves : matricule, isolation, archivage et recherche."""

from datetime import date
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.models.student import Student
from tests.factories import (
    make_academic_year,
    make_classroom,
    make_level,
    make_school,
    make_student,
    make_user,
)
from tests.helpers import auth_headers


def _payload(year_id: str, classroom_id: str, suffix: str) -> dict[str, object]:
    return {
        "academic_year_id": year_id,
        "classroom_id": classroom_id,
        "last_name": f"Nom{suffix}",
        "first_name": "Koffi",
        "birth_date": "2015-01-01",
    }


def test_matricule_sequentiel_par_annee_et_par_ecole(
    client: TestClient, db_session: Session
) -> None:
    """D012 : AAAA-NNNN, compteur remis à zéro pour une autre année."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    entetes = auth_headers(directeur)
    niveau = make_level(db_session, ecole)
    annee_a = make_academic_year(db_session, ecole, start=date(2026, 9, 1))
    annee_b = make_academic_year(db_session, ecole, start=date(2027, 9, 1), is_current=False)
    classe_a = make_classroom(db_session, ecole, annee_a, niveau)
    classe_b = make_classroom(db_session, ecole, annee_b, niveau)

    premier = client.post(
        "/api/v1/students",
        headers=entetes,
        json=_payload(str(annee_a.id), str(classe_a.id), "Un"),
    )
    deuxieme = client.post(
        "/api/v1/students",
        headers=entetes,
        json=_payload(str(annee_a.id), str(classe_a.id), "Deux"),
    )
    nouvelle_annee = client.post(
        "/api/v1/students",
        headers=entetes,
        json=_payload(str(annee_b.id), str(classe_b.id), "Trois"),
    )

    assert [r.json()["matricule"] for r in (premier, deuxieme, nouvelle_annee)] == [
        "2026-0001",
        "2026-0002",
        "2027-0001",
    ]


def test_eleve_d_une_autre_ecole_renvoie_404(client: TestClient, db_session: Session) -> None:
    """Aucune fuite d'existence d'élève entre écoles."""
    ecole_a = make_school(db_session, "École A")
    ecole_b = make_school(db_session, "École B")
    directeur_a = make_user(db_session, ecole_a, Role.DIRECTOR)
    annee_b = make_academic_year(db_session, ecole_b)
    eleve_b = make_student(db_session, ecole_b, annee_b)
    entetes = auth_headers(directeur_a)

    assert client.get(f"/api/v1/students/{eleve_b.id}", headers=entetes).status_code == 404
    assert (
        client.patch(
            f"/api/v1/students/{eleve_b.id}",
            headers=entetes,
            json={"last_name": "Modifié"},
        ).status_code
        == 404
    )


def test_archivage_sans_suppression_physique(client: TestClient, db_session: Session) -> None:
    """Un élève archivé reste en base et sort des listes par défaut."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))
    eleve = client.post(
        "/api/v1/students",
        headers=auth_headers(secretaire),
        json=_payload(str(annee.id), str(classe.id), uuid4().hex[:6]),
    ).json()

    reponse = client.patch(
        f"/api/v1/students/{eleve['id']}",
        headers=auth_headers(secretaire),
        json={"archive": True},
    )
    db_session.expire_all()

    assert reponse.status_code == 200
    assert reponse.json()["archived_at"] is not None
    assert db_session.get(Student, eleve["id"]) is not None
    liste = client.get("/api/v1/students", headers=auth_headers(secretaire))
    assert liste.json()["total"] == 0
    assert (
        client.get(
            "/api/v1/students?include_archived=true", headers=auth_headers(secretaire)
        ).json()["total"]
        == 1
    )


def test_recherche_par_nom_matricule_et_telephone_du_parent(
    client: TestClient, db_session: Session
) -> None:
    """F3.4 : une seule recherche couvre nom, matricule et téléphone."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))
    entetes = auth_headers(secretaire)
    eleve = client.post(
        "/api/v1/students",
        headers=entetes,
        json=_payload(str(annee.id), str(classe.id), "Recherche"),
    ).json()
    parent = client.post(
        "/api/v1/guardians",
        headers=entetes,
        json={"full_name": "Mère", "phone": "90112233", "is_whatsapp": True},
    ).json()
    client.post(
        f"/api/v1/students/{eleve['id']}/guardians",
        headers=entetes,
        json={"guardian_id": parent["id"], "relationship": "mère", "is_primary": True},
    )

    for terme in ("NomRecherche", eleve["matricule"], "90112233"):
        reponse = client.get(f"/api/v1/students/search?q={terme}", headers=entetes)
        assert reponse.status_code == 200
        assert [item["id"] for item in reponse.json()["items"]] == [eleve["id"]]


def test_inscriptions_accessibles_depuis_la_fiche_eleve(
    client: TestClient, db_session: Session
) -> None:
    """Les endpoints imbriqués listent et créent les inscriptions d'un élève."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    entetes = auth_headers(secretaire)
    niveau = make_level(db_session, ecole)
    annee_a = make_academic_year(db_session, ecole, start=date(2026, 9, 1))
    annee_b = make_academic_year(
        db_session, ecole, start=date(2027, 9, 1), label="2027-2028-abcdef", is_current=False
    )
    classe_a = make_classroom(db_session, ecole, annee_a, niveau)
    classe_b = make_classroom(db_session, ecole, annee_b, niveau, name="B")
    eleve = client.post(
        "/api/v1/students",
        headers=entetes,
        json=_payload(str(annee_a.id), str(classe_a.id), "Imbrique"),
    ).json()

    liste = client.get(f"/api/v1/students/{eleve['id']}/enrollments", headers=entetes)
    assert liste.json()["total"] == 1
    assert liste.json()["items"][0]["classroom_id"] == str(classe_a.id)

    creation = client.post(
        f"/api/v1/students/{eleve['id']}/enrollments",
        headers=entetes,
        json={"academic_year_id": str(annee_b.id), "classroom_id": str(classe_b.id)},
    )
    assert creation.status_code == 201
    liste = client.get(f"/api/v1/students/{eleve['id']}/enrollments", headers=entetes)
    assert liste.json()["total"] == 2


def test_creation_eleve_reservee_aux_gestionnaires(client: TestClient, db_session: Session) -> None:
    """Le comptable et l'enseignant ne créent pas d'élève dans ce jalon."""
    ecole = make_school(db_session)
    annee = make_academic_year(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, make_level(db_session, ecole))
    payload = _payload(str(annee.id), str(classe.id), "Role")

    for role, attendu in ((Role.DIRECTOR, 201), (Role.SECRETARY, 201), (Role.ACCOUNTANT, 403)):
        acteur = make_user(db_session, ecole, role)
        reponse = client.post("/api/v1/students", headers=auth_headers(acteur), json=payload)
        assert reponse.status_code == attendu
