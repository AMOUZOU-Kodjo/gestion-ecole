"""M3 : barèmes, génération idempotente, remises et isolation."""

from datetime import date
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.roles import Role
from app.core.structure import DiscountKind, StudentFeeStatus
from app.models.audit_log import AuditLog
from app.models.fees import StudentFee
from app.services.fees import allocate_discount
from tests.factories import (
    make_academic_year,
    make_classroom,
    make_enrollment,
    make_fee_schedule,
    make_fee_type,
    make_level,
    make_school,
    make_student,
    make_user,
)
from tests.helpers import auth_headers


def _payload_schedule(year: str, level: str, fee_type: str, total: int) -> dict[str, object]:
    return {
        "academic_year_id": year,
        "level_id": level,
        "fee_type_id": fee_type,
        "total_amount": total,
        "lines": [
            {"rank": 0, "due_date": "2026-10-01", "amount": 100},
            {"rank": 1, "due_date": "2026-11-01", "amount": 100},
            {"rank": 2, "due_date": "2026-12-01", "amount": 1},
        ],
    }


def test_allocation_entiere_sans_perte_et_sans_depassement() -> None:
    """D017 : l'arrondi profite à la dernière tranche, jamais au-delà du solde."""
    assert allocate_discount([100, 100, 1], DiscountKind.PERCENT, 50) == [50, 50, 1]
    assert allocate_discount([1, 1, 1, 1], DiscountKind.PERCENT, 50) == [0, 0, 1, 1]
    assert allocate_discount([100, 100], DiscountKind.AMOUNT, 150) == [75, 75]
    assert allocate_discount([], DiscountKind.PERCENT, 50) == []
    with pytest.raises(ApiError) as erreur:
        allocate_discount([100, 100], DiscountKind.AMOUNT, 201)
    assert erreur.value.code == "DISCOUNT_EXCEEDS_BALANCE"


def test_creation_barème_valide_total_et_code_unique(
    client: TestClient, db_session: Session
) -> None:
    """Le total doit être la somme des tranches ; les codes sont uniques par école."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    entetes = auth_headers(directeur)
    annee = make_academic_year(db_session, ecole)
    niveau = make_level(db_session, ecole)

    type_frais = client.post(
        "/api/v1/fee-types", headers=entetes, json={"name": "Scolarité", "code": "SCOL"}
    )
    assert type_frais.status_code == 201
    assert (
        client.post(
            "/api/v1/fee-types", headers=entetes, json={"name": "Autre", "code": "SCOL"}
        ).status_code
        == 409
    )

    donnees = _payload_schedule(str(annee.id), str(niveau.id), type_frais.json()["id"], 200)
    assert client.post("/api/v1/fee-schedules", headers=entetes, json=donnees).status_code == 422
    donnees["total_amount"] = 201
    premier = client.post("/api/v1/fee-schedules", headers=entetes, json=donnees)
    assert premier.status_code == 201, premier.text
    assert len(premier.json()["lines"]) == 3
    assert client.post("/api/v1/fee-schedules", headers=entetes, json=donnees).status_code == 409


def test_generation_idempotente_et_remise_pourcentage(
    client: TestClient, db_session: Session
) -> None:
    """Deux générations ne dupliquent rien ; la remise s'applique aux impayées."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    entetes = auth_headers(directeur)
    annee = make_academic_year(db_session, ecole)
    niveau = make_level(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, niveau)
    eleve = make_student(db_session, ecole, annee)
    inscription = make_enrollment(db_session, ecole, eleve, annee, classe)
    type_frais = make_fee_type(db_session, ecole)
    make_fee_schedule(db_session, ecole, annee, niveau, type_frais, amounts=(100, 100, 3))

    remise = client.post(
        f"/api/v1/enrollments/{inscription.id}/discounts",
        headers=entetes,
        json={"kind": "percent", "value": 50, "reason": "Bourse interne"},
    )
    assert remise.status_code == 201, remise.text
    assert remise.json()["approved_by"] == str(directeur.id)

    premiere = client.post(f"/api/v1/enrollments/{inscription.id}/generate-fees", headers=entetes)
    assert premiere.status_code == 200, premiere.text
    rapport = premiere.json()
    assert rapport["created"] == 3 and rapport["total"] == 3
    assert [fee["amount_due"] for fee in rapport["fees"]] == [50, 50, 1]
    assert all(fee["status"] == StudentFeeStatus.UNPAID.value for fee in rapport["fees"])

    deuxieme = client.post(f"/api/v1/enrollments/{inscription.id}/generate-fees", headers=entetes)
    assert deuxieme.status_code == 200
    assert deuxieme.json()["created"] == 0 and deuxieme.json()["total"] == 3
    fees_en_base = db_session.scalars(
        select(StudentFee).where(StudentFee.enrollment_id == inscription.id)
    ).all()
    assert len(fees_en_base) == 3

    audit = db_session.query(AuditLog).filter(AuditLog.action == "FEES_GENERATED").count()
    assert audit == 2


def test_remise_montant_fixe_et_refus_depassement(client: TestClient, db_session: Session) -> None:
    """Montant fixe réparti au prorata, une seule remise par inscription."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    entetes = auth_headers(directeur)
    annee = make_academic_year(db_session, ecole)
    niveau = make_level(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, niveau)
    type_frais = make_fee_type(db_session, ecole)
    make_fee_schedule(db_session, ecole, annee, niveau, type_frais, amounts=(100, 100))

    eleve_a = make_student(db_session, ecole, annee, last_name="A")
    inscription_a = make_enrollment(db_session, ecole, eleve_a, annee, classe)
    client.post(f"/api/v1/enrollments/{inscription_a.id}/generate-fees", headers=entetes)
    remise = client.post(
        f"/api/v1/enrollments/{inscription_a.id}/discounts",
        headers=entetes,
        json={"kind": "amount", "value": 150, "reason": "Remise exceptionnelle"},
    )
    assert remise.status_code == 201, remise.text
    fees = client.get(f"/api/v1/enrollments/{inscription_a.id}/fees", headers=entetes).json()
    assert [fee["amount_due"] for fee in fees["items"]] == [25, 25]
    assert (
        client.post(
            f"/api/v1/enrollments/{inscription_a.id}/discounts",
            headers=entetes,
            json={"kind": "amount", "value": 10, "reason": "Deuxième"},
        ).status_code
        == 409
    )

    eleve_b = make_student(db_session, ecole, annee, last_name="B")
    inscription_b = make_enrollment(db_session, ecole, eleve_b, annee, classe)
    client.post(f"/api/v1/enrollments/{inscription_b.id}/generate-fees", headers=entetes)
    exces = client.post(
        f"/api/v1/enrollments/{inscription_b.id}/discounts",
        headers=entetes,
        json={"kind": "amount", "value": 500, "reason": "Trop"},
    )
    assert exces.status_code == 400
    assert exces.json()["error"]["code"] == "DISCOUNT_EXCEEDS_BALANCE"


def test_isolation_des_ressources_entre_écoles(client: TestClient, db_session: Session) -> None:
    """Aucune ressource financière d'une autre école n'est accessible."""
    ecole_a = make_school(db_session, "École A")
    ecole_b = make_school(db_session, "École B")
    directeur_a = make_user(db_session, ecole_a, Role.DIRECTOR)
    entetes = auth_headers(directeur_a)
    annee_b = make_academic_year(db_session, ecole_b)
    niveau_b = make_level(db_session, ecole_b)
    classe_b = make_classroom(db_session, ecole_b, annee_b, niveau_b)
    eleve_b = make_student(db_session, ecole_b, annee_b)
    inscription_b = make_enrollment(db_session, ecole_b, eleve_b, annee_b, classe_b)
    type_b = make_fee_type(db_session, ecole_b)
    barème_b = make_fee_schedule(db_session, ecole_b, annee_b, niveau_b, type_b)
    client.post(
        f"/api/v1/enrollments/{inscription_b.id}/generate-fees",
        headers=auth_headers(make_user(db_session, ecole_b, Role.DIRECTOR)),
    )

    assert client.get(f"/api/v1/fee-schedules/{barème_b.id}", headers=entetes).status_code == 404
    assert (
        client.post(
            f"/api/v1/enrollments/{inscription_b.id}/generate-fees", headers=entetes
        ).status_code
        == 404
    )
    assert (
        client.get(f"/api/v1/enrollments/{inscription_b.id}/fees", headers=entetes).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/enrollments/{inscription_b.id}/discounts",
            headers=entetes,
            json={"kind": "amount", "value": 10, "reason": "Test"},
        ).status_code
        == 404
    )

    forge = client.post(
        "/api/v1/fee-types",
        headers=entetes,
        json={"school_id": str(ecole_b.id), "name": "Forge", "code": "FORGE"},
    )
    assert forge.status_code == 422
    assert forge.json()["error"]["code"] == "VALIDATION_ERROR"


def test_permissions_et_absence_de_barème(client: TestClient, db_session: Session) -> None:
    """Écriture frais : directeur/secrétaire ; remise : directeur seulement."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    secretaire = make_user(db_session, ecole, Role.SECRETARY)
    enseignant = make_user(db_session, ecole, Role.TEACHER)
    annee = make_academic_year(db_session, ecole)
    niveau = make_level(db_session, ecole)
    classe = make_classroom(db_session, ecole, annee, niveau)
    eleve = make_student(db_session, ecole, annee)
    inscription = make_enrollment(db_session, ecole, eleve, annee, classe)

    assert (
        client.post(
            "/api/v1/fee-types",
            headers=auth_headers(secretaire),
            json={"name": "Scolarité", "code": f"S{uuid4().hex[:6]}"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/fee-types",
            headers=auth_headers(enseignant),
            json={"name": "Interdit", "code": f"T{uuid4().hex[:6]}"},
        ).status_code
        == 403
    )

    sans_bareme = client.post(
        f"/api/v1/enrollments/{inscription.id}/generate-fees", headers=auth_headers(directeur)
    )
    assert sans_bareme.status_code == 404
    assert sans_bareme.json()["error"]["code"] == "FEE_SCHEDULE_NOT_FOUND"

    type_frais = make_fee_type(db_session, ecole)
    make_fee_schedule(db_session, ecole, annee, niveau, type_frais, amounts=(100,))
    refus = client.post(
        f"/api/v1/enrollments/{inscription.id}/discounts",
        headers=auth_headers(secretaire),
        json={"kind": "amount", "value": 10, "reason": "Secrétaire"},
    )
    assert refus.status_code == 403

    annee.closed_at = date(2026, 12, 20)
    db_session.flush()
    fermee = client.post(
        f"/api/v1/enrollments/{inscription.id}/generate-fees", headers=auth_headers(directeur)
    )
    assert fermee.status_code == 409
    assert fermee.json()["error"]["code"] == "YEAR_CLOSED"


def test_changement_de_classe_recalcule_les_impayes(
    client: TestClient, db_session: Session
) -> None:
    """Les échéances payées sont conservées, les impayées annulées puis régénérées."""
    ecole = make_school(db_session)
    directeur = make_user(db_session, ecole, Role.DIRECTOR)
    entetes = auth_headers(directeur)
    annee = make_academic_year(db_session, ecole)
    niveau_a = make_level(db_session, ecole, name="Niveau A")
    niveau_b = make_level(db_session, ecole, name="Niveau B")
    classe_a = make_classroom(db_session, ecole, annee, niveau_a)
    classe_b = make_classroom(db_session, ecole, annee, niveau_b)
    eleve = make_student(db_session, ecole, annee)
    inscription = make_enrollment(db_session, ecole, eleve, annee, classe_a)
    type_frais = make_fee_type(db_session, ecole)
    make_fee_schedule(db_session, ecole, annee, niveau_a, type_frais, amounts=(100, 50))
    make_fee_schedule(db_session, ecole, annee, niveau_b, type_frais, amounts=(200, 300))

    client.post(f"/api/v1/enrollments/{inscription.id}/generate-fees", headers=entetes)
    fees_initiales = list(
        db_session.scalars(
            select(StudentFee).where(StudentFee.enrollment_id == inscription.id)
        ).all()
    )
    fees_initiales[0].amount_paid = 100
    fees_initiales[0].status = StudentFeeStatus.PAID
    db_session.flush()

    changement = client.patch(
        f"/api/v1/enrollments/{inscription.id}",
        headers=entetes,
        json={"classroom_id": str(classe_b.id)},
    )
    assert changement.status_code == 200, changement.text

    apres = list(
        db_session.scalars(
            select(StudentFee).where(StudentFee.enrollment_id == inscription.id)
        ).all()
    )
    statuts = [fee.status for fee in apres]
    assert statuts.count(StudentFeeStatus.PAID) == 1
    assert statuts.count(StudentFeeStatus.CANCELLED) == 1
    assert statuts.count(StudentFeeStatus.UNPAID) == 2
    assert sum(fee.amount_due for fee in apres if fee.status is StudentFeeStatus.UNPAID) == 500
    assert db_session.query(AuditLog).filter(AuditLog.action == "FEES_RECALCULATED").count() == 1
