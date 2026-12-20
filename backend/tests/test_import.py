"""Import CSV d'élèves : prévisualisation, erreurs ligne par ligne et isolation."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.models.guardian import Guardian
from app.models.student import Enrollment, MatriculeCounter, Student
from tests.factories import make_academic_year, make_classroom, make_level, make_school, make_user
from tests.helpers import auth_headers

ENTETES = "last_name;first_name;birth_date;sex;classroom;status"


def _csv(*lignes: str, entetes: str = ENTETES) -> dict[str, Any]:
    """Construire un upload multipart pour le endpoint d'import."""
    contenu = "\n".join((entetes, *lignes)) + "\n"
    return {
        "files": {"fichier": ("eleves.csv", contenu.encode("utf-8"), "text/csv")},
    }


def test_import_cree_les_eleves_sans_parent(client: TestClient, db_session: Session) -> None:
    """D009/D014 : seuls les élèves sont créés ; les matricules suivent D012."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    make_classroom(db_session, ecole, annee, make_level(db_session, ecole), name="CE2-A")
    entetes = auth_headers(secretaire)
    envoi = _csv(
        "Doe;Koffi;2015-01-01;M;CE2-A;enrolled",
        "Doe;Aminata;;F;CE2-A;enrolled",
    )

    reponse = client.post("/api/v1/students/import", headers=entetes, **envoi)

    assert reponse.status_code == 200
    rapport = reponse.json()
    assert rapport["dry_run"] is False
    assert rapport["total"] == 2
    assert rapport["created"] == 2
    assert rapport["failed"] == 0
    assert [ligne["matricule"] for ligne in rapport["lines"]] == ["2026-0001", "2026-0002"]
    assert db_session.scalar(select(func.count()).select_from(Student)) == 2
    assert db_session.scalar(select(func.count()).select_from(Enrollment)) == 2
    assert db_session.scalar(select(func.count()).select_from(Guardian)) == 0


def test_dry_run_ne_modifie_rien(client: TestClient, db_session: Session) -> None:
    """La prévisualisation estime les matricules sans créer ni compteur."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    make_classroom(db_session, ecole, annee, make_level(db_session, ecole), name="CE2-B")

    reponse = client.post(
        "/api/v1/students/import",
        headers=auth_headers(secretaire),
        params={"dry_run": True},
        **_csv("Doe;Koffi;2015-01-01;M;CE2-B;enrolled"),
    )

    assert reponse.status_code == 200
    rapport = reponse.json()
    assert rapport["dry_run"] is True
    assert rapport["created"] == 0
    assert rapport["lines"][0]["matricule"] == "2026-0001"
    assert rapport["lines"][0]["id"] is None
    assert db_session.scalar(select(func.count()).select_from(Student)) == 0
    assert db_session.scalar(select(func.count()).select_from(MatriculeCounter)) == 0


def test_rapport_erreurs_ligne_par_ligne(client: TestClient, db_session: Session) -> None:
    """Chaque ligne invalide est signalée sans bloquer les lignes valides."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    annee = make_academic_year(db_session, ecole)
    make_classroom(db_session, ecole, annee, make_level(db_session, ecole), name="CE2-C")

    reponse = client.post(
        "/api/v1/students/import",
        headers=auth_headers(secretaire),
        **_csv(
            "Valide;Koffi;2015-01-01;M;CE2-C;enrolled",
            ";SansNom;2015-01-01;M;CE2-C;enrolled",
            "Date;Koffi;01/01/2015;M;CE2-C;enrolled",
            "Classe;Koffi;2015-01-01;M;INCONNUE;enrolled",
            "Statut;Koffi;2015-01-01;M;CE2-C;inscrit",
            "Libre;Aminata;;;CE2-C;",
        ),
    )

    assert reponse.status_code == 200
    rapport = reponse.json()
    assert rapport["total"] == 6
    assert rapport["created"] == 2
    assert rapport["failed"] == 4
    assert [(e["line"], e["code"]) for e in rapport["errors"]] == [
        (3, "REQUIRED"),
        (4, "DATE_INVALID"),
        (5, "CLASSROOM_NOT_FOUND"),
        (6, "STATUS_INVALID"),
    ]
    assert [ligne["matricule"] for ligne in rapport["lines"]] == ["2026-0001", "2026-0002"]
    assert db_session.scalar(select(func.count()).select_from(Student)) == 2


def test_entetes_invalides_sont_refuses(client: TestClient, db_session: Session) -> None:
    """Un en-tête non conforme n'entraîne aucune création partielle."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    make_academic_year(db_session, ecole)

    reponse = client.post(
        "/api/v1/students/import",
        headers=auth_headers(secretaire),
        **_csv("Doe;Koffi", entetes="nom;prenom"),
    )

    assert reponse.status_code == 422
    assert reponse.json()["error"]["code"] == "CSV_INVALID_HEADER"
    assert db_session.scalar(select(func.count()).select_from(Student)) == 0


def test_classe_d_une_autre_ecole_est_refusee(client: TestClient, db_session: Session) -> None:
    """RG10 : une classe d'une autre école n'est pas résolue."""
    ecole_a = make_school(db_session, "École A")
    ecole_b = make_school(db_session, "École B")
    secretaire = make_user(db_session, ecole_a, Role.SECRETARY)
    make_academic_year(db_session, ecole_a)
    annee_b = make_academic_year(db_session, ecole_b)
    make_classroom(db_session, ecole_b, annee_b, make_level(db_session, ecole_b), name="ETRANGER")

    reponse = client.post(
        "/api/v1/students/import",
        headers=auth_headers(secretaire),
        **_csv("Doe;Koffi;2015-01-01;M;ETRANGER;enrolled"),
    )

    assert reponse.status_code == 200
    assert [(e["line"], e["code"]) for e in reponse.json()["errors"]] == [
        (2, "CLASSROOM_NOT_FOUND")
    ]
    assert db_session.scalar(select(func.count()).select_from(Student)) == 0


def test_import_sans_annee_courante_est_refuse(client: TestClient, db_session: Session) -> None:
    """L'année d'import est celle marquée courante et non clôturée."""
    ecole = make_school(db_session)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    make_academic_year(db_session, ecole, is_current=False)

    reponse = client.post(
        "/api/v1/students/import",
        headers=auth_headers(secretaire),
        **_csv("Doe;Koffi;2015-01-01;M;CE2-A;enrolled"),
    )

    assert reponse.status_code == 409
    assert reponse.json()["error"]["code"] == "NO_CURRENT_YEAR"


def test_import_reserve_aux_gestionnaires(client: TestClient, db_session: Session) -> None:
    """Le comptable et l'enseignant n'importent pas d'élèves (D013)."""
    ecole = make_school(db_session)
    annee = make_academic_year(db_session, ecole)
    make_classroom(db_session, ecole, annee, make_level(db_session, ecole), name="CE2-D")
    envoi = _csv("Doe;Koffi;2015-01-01;M;CE2-D;enrolled")

    for role in (Role.DIRECTOR, Role.SECRETARY, Role.ACCOUNTANT, Role.TEACHER):
        acteur = make_user(db_session, ecole, role)
        reponse = client.post("/api/v1/students/import", headers=auth_headers(acteur), **envoi)
        assert reponse.status_code == (200 if role in (Role.DIRECTOR, Role.SECRETARY) else 403)
