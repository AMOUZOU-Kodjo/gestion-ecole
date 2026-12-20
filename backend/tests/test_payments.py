"""Tests du jalon M4 : paiements, reçus, annulation et clôture."""

import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.core.roles import Role
from app.models.payments import CancellationRequest, Payment, PaymentAllocation, Receipt
from app.schemas.payments import PaymentCreate
from app.services.payments import create_payment
from tests.factories import (
    make_academic_year,
    make_classroom,
    make_enrollment,
    make_level,
    make_school,
    make_student,
    make_student_fee,
    make_user,
)


def _installation(db: Session) -> tuple[object, object, object, object, str]:
    ecole = make_school(db)
    directeur = make_user(db, ecole, Role.DIRECTOR)
    comptable = make_user(db, ecole, Role.ACCOUNTANT)
    annee = make_academic_year(db, ecole)
    niveau = make_level(db, ecole)
    classe = make_classroom(db, ecole, annee, niveau)
    eleve = make_student(db, ecole, annee)
    inscription = make_enrollment(db, ecole, eleve, annee, classe)
    return ecole, comptable, directeur, inscription, ""


def _entetes(client: TestClient, identifiant: str, mot_de_passe: str) -> dict[str, str]:
    connexion = client.post(
        "/api/v1/auth/login", json={"identifier": identifiant, "password": mot_de_passe}
    )
    assert connexion.status_code == 200, connexion.text
    return {"Authorization": f"Bearer {connexion.json()['access_token']}"}


def test_paiement_impute_ancienne_echéance_et_genere_recu(
    client: TestClient, db_session: Session
) -> None:
    """RG5 : imputation sur la plus ancienne ; RG2 : reçu R-AAAA-000001."""
    _ecole, comptable, _directeur, inscription, _ = _installation(db_session)
    fee1 = make_student_fee(
        db_session, inscription.school_id, inscription, amount_due=100, due_date=date(2026, 10, 1)
    )
    fee2 = make_student_fee(
        db_session,
        inscription.school_id,
        inscription,
        label="Tranche 2",
        amount_due=50,
        due_date=date(2026, 11, 1),
    )
    db_session.commit()
    entetes = _entetes(client, comptable.email, "motdepasse123")

    reponse = client.post(
        "/api/v1/payments",
        headers={**entetes, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 80,
            "method": "cash",
            "payer_name": "Parent",
        },
    )
    assert reponse.status_code == 201, reponse.text
    paiement = reponse.json()
    assert paiement["receipt_number"] == "R-2026-000001"
    assert paiement["unallocated_amount"] == 0
    assert len(paiement["allocations"]) == 1
    assert paiement["allocations"][0]["student_fee_id"] == str(fee1.id)
    db_session.expire_all()
    assert db_session.get(type(fee1), fee1.id).amount_paid == 80

    recu = client.get("/api/v1/receipts", headers=entetes)
    assert recu.status_code == 200
    assert recu.json()["items"][0]["number"] == "R-2026-000001"
    assert fee2 is not None


def test_idempotence_sans_double_imputation(client: TestClient, db_session: Session) -> None:
    """Une clé rejouée renvoie la même réponse sans créer de second paiement."""
    _ecole, comptable, _directeur, inscription, _ = _installation(db_session)
    make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    db_session.commit()
    entetes = _entetes(client, comptable.email, "motdepasse123")
    cle = uuid.uuid4().hex
    corps = {
        "enrollment_id": str(inscription.id),
        "amount": 30,
        "method": "cash",
        "payer_name": "Parent",
    }

    premiere = client.post(
        "/api/v1/payments", headers={**entetes, "Idempotency-Key": cle}, json=corps
    )
    seconde = client.post(
        "/api/v1/payments", headers={**entetes, "Idempotency-Key": cle}, json=corps
    )
    assert premiere.status_code == 201 and seconde.status_code == 200
    assert premiere.json()["id"] == seconde.json()["id"]
    assert len(db_session.scalars(select(Payment)).all()) == 1
    assert len(db_session.scalars(select(Receipt)).all()) == 1


def test_avance_creditée_sans_solde_negatif(client: TestClient, db_session: Session) -> None:
    """P003 : l'excédent reste sur le paiement et les échéances ne passent pas en négatif."""
    _ecole, comptable, _directeur, inscription, _ = _installation(db_session)
    fee = make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    db_session.commit()
    entetes = _entetes(client, comptable.email, "motdepasse123")

    refus = client.post(
        "/api/v1/payments",
        headers={**entetes, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 150,
            "method": "cash",
            "payer_name": "Parent",
        },
    )
    assert refus.status_code == 400
    assert refus.json()["error"]["code"] == "PAYMENT_EXCEEDS_BALANCE"

    avance = client.post(
        "/api/v1/payments",
        headers={**entetes, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 150,
            "method": "cash",
            "payer_name": "Parent",
            "allow_advance": True,
        },
    )
    assert avance.status_code == 201, avance.text
    assert avance.json()["unallocated_amount"] == 50
    db_session.expire(fee)
    assert fee.amount_paid == 100
    assert db_session.get(type(fee), fee.id).status.value == "paid"


def test_mobile_money_sans_reference_refuse(client: TestClient, db_session: Session) -> None:
    """F5.1 : une référence est obligatoire pour le mobile money."""
    _ecole, comptable, _directeur, inscription, _ = _installation(db_session)
    make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    db_session.commit()
    entetes = _entetes(client, comptable.email, "motdepasse123")
    reponse = client.post(
        "/api/v1/payments",
        headers={**entetes, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 100,
            "method": "mobile_money",
            "payer_name": "Parent",
        },
    )
    assert reponse.status_code == 422
    assert reponse.json()["error"]["code"] == "VALIDATION_ERROR"


def test_annulation_demandee_par_comptable_puis_approuvee_par_directeur(
    client: TestClient, db_session: Session
) -> None:
    """RG9 : le comptable ne peut pas annuler seul ; RG6 : aucune suppression physique."""
    _ecole, comptable, directeur, inscription, _ = _installation(db_session)
    fee = make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    db_session.commit()
    entetes_comptable = _entetes(client, comptable.email, "motdepasse123")
    entetes_directeur = _entetes(client, directeur.email, "motdepasse123")
    paiement = client.post(
        "/api/v1/payments",
        headers={**entetes_comptable, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 100,
            "method": "cash",
            "payer_name": "Parent",
        },
    ).json()

    demande = client.post(
        f"/api/v1/payments/{paiement['id']}/cancellation-requests",
        headers=entetes_comptable,
        json={"reason": "Erreur de saisie"},
    )
    assert demande.status_code == 201, demande.text
    demande_id = demande.json()["id"]

    refus_directeur = client.post(
        f"/api/v1/cancellation-requests/{demande_id}/approve",
        headers=entetes_comptable,
        json={},
    )
    assert refus_directeur.status_code == 403

    approbation = client.post(
        f"/api/v1/cancellation-requests/{demande_id}/approve",
        headers=entetes_directeur,
        json={"reason": "Annulation justifiée"},
    )
    assert approbation.status_code == 200, approbation.text
    db_session.expire_all()
    assert db_session.get(Payment, paiement["id"]).status.value == "cancelled"
    assert db_session.get(type(fee), fee.id).amount_paid == 0
    recu = db_session.scalar(select(Receipt))
    assert recu is not None and recu.cancelled_at is not None
    assert len(db_session.scalars(select(CancellationRequest)).all()) == 1


def test_verification_publique_du_recu_sans_connexion(
    client: TestClient, db_session: Session
) -> None:
    """Le QR code vérifie un reçu avec HMAC, même annulé."""
    _ecole, comptable, _directeur, inscription, _ = _installation(db_session)
    make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    db_session.commit()
    entetes = _entetes(client, comptable.email, "motdepasse123")
    paiement = client.post(
        "/api/v1/payments",
        headers={**entetes, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 100,
            "method": "cash",
            "payer_name": "Parent",
        },
    ).json()
    recu = client.get("/api/v1/receipts", headers=entetes).json()["items"][0]
    parametres = parse_qs(urlparse(recu["verify_url"]).query)

    verification = client.get(
        "/api/v1/public/receipts/verify",
        params={
            "school_id": parametres["school_id"][0],
            "number": parametres["number"][0],
            "signature": parametres["signature"][0],
        },
    )
    assert verification.status_code == 200, verification.text
    assert verification.json()["number"] == paiement["receipt_number"]
    assert verification.json()["student_name"] == "Koffi Doe"

    mauvaise = client.get(
        "/api/v1/public/receipts/verify",
        params={
            "school_id": parametres["school_id"][0],
            "number": parametres["number"][0],
            "signature": "signature-invalide",
        },
    )
    assert mauvaise.status_code == 404


def test_pdf_du_recu_est_genere_a_la_demande(client: TestClient, db_session: Session) -> None:
    """Le reçu est un PDF A5, avec mention d'annulation après validation."""
    _ecole, comptable, directeur, inscription, _ = _installation(db_session)
    make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    db_session.commit()
    entetes_comptable = _entetes(client, comptable.email, "motdepasse123")
    entetes_directeur = _entetes(client, directeur.email, "motdepasse123")
    paiement = client.post(
        "/api/v1/payments",
        headers={**entetes_comptable, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 100,
            "method": "cash",
            "payer_name": "Parent",
        },
    ).json()
    recu = client.get("/api/v1/receipts", headers=entetes_comptable).json()["items"][0]

    pdf = client.get(f"/api/v1/receipts/{recu['id']}/pdf", headers=entetes_comptable)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    demande = client.post(
        f"/api/v1/payments/{paiement['id']}/cancellation-requests",
        headers=entetes_comptable,
        json={"reason": "Test PDF"},
    ).json()
    client.post(
        f"/api/v1/cancellation-requests/{demande['id']}/approve",
        headers=entetes_directeur,
        json={},
    )
    annule = client.get(f"/api/v1/receipts/{recu['id']}/pdf", headers=entetes_comptable)
    assert annule.status_code == 200
    assert annule.content[:4] == b"%PDF"


def test_cloture_de_caisse_calcule_ecarts_et_validation_directeur(
    client: TestClient, db_session: Session
) -> None:
    """F5.6 : écarts par moyen et validation réservée au directeur."""
    _ecole, comptable, directeur, inscription, _ = _installation(db_session)
    make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    db_session.commit()
    entetes_comptable = _entetes(client, comptable.email, "motdepasse123")
    entetes_directeur = _entetes(client, directeur.email, "motdepasse123")
    maintenant = datetime.now(UTC)
    client.post(
        "/api/v1/payments",
        headers={**entetes_comptable, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 100,
            "method": "cash",
            "payer_name": "Parent",
            "paid_at": maintenant.isoformat(),
        },
    )
    jour = maintenant.date()

    cloture = client.post(
        "/api/v1/cash-closings",
        headers=entetes_comptable,
        json={
            "closing_date": jour.isoformat(),
            "counted_cash": 90,
            "counted_mobile_money": 0,
            "counted_bank": 0,
            "counted_cheque": 0,
        },
    )
    assert cloture.status_code == 201, cloture.text
    donnees = cloture.json()
    assert donnees["expected_amounts"]["cash"] == 100
    assert donnees["counted_amounts"]["cash"] == 90
    assert donnees["difference_amounts"]["cash"] == 10
    assert donnees["status"] == "open"

    doublon = client.post(
        "/api/v1/cash-closings",
        headers=entetes_comptable,
        json={
            "closing_date": jour.isoformat(),
            "counted_cash": 100,
            "counted_mobile_money": 0,
            "counted_bank": 0,
            "counted_cheque": 0,
        },
    )
    assert doublon.status_code == 409

    refus = client.post(
        f"/api/v1/cash-closings/{donnees['id']}/approve", headers=entetes_comptable, json={}
    )
    assert refus.status_code == 403
    approbation = client.post(
        f"/api/v1/cash-closings/{donnees['id']}/approve", headers=entetes_directeur, json={}
    )
    assert approbation.status_code == 200
    assert approbation.json()["status"] == "approved"


def test_school_id_forge_est_refuse_et_rôle_enseignant_interdit(
    client: TestClient, db_session: Session
) -> None:
    """Un school_id forgé reste refusé et la caisse est interdite aux enseignants."""
    ecole, comptable, _directeur, inscription, _ = _installation(db_session)
    enseignant = make_user(db_session, ecole, Role.TEACHER)
    db_session.commit()
    entetes_comptable = _entetes(client, comptable.email, "motdepasse123")
    entetes_enseignant = _entetes(client, enseignant.email, "motdepasse123")

    reponse = client.post(
        "/api/v1/payments",
        headers={**entetes_comptable, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 50,
            "method": "cash",
            "payer_name": "Parent",
            "school_id": str(uuid.uuid4()),
        },
    )
    assert reponse.status_code == 422
    assert reponse.json()["error"]["code"] == "VALIDATION_ERROR"

    refus = client.post(
        "/api/v1/payments",
        headers={**entetes_enseignant, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 50,
            "method": "cash",
            "payer_name": "Parent",
        },
    )
    assert refus.status_code == 403
    assert refus.json()["error"]["code"] == "FORBIDDEN"


def test_numérotation_sans_trou_entre_écoles(client: TestClient, db_session: Session) -> None:
    """RG2 : les séquences sont indépendantes par école et par année."""
    ecole_a, comptable_a, _directeur_a, inscription_a, _ = _installation(db_session)
    ecole_b = make_school(db_session, "École B")
    comptable_b = make_user(db_session, ecole_b, Role.ACCOUNTANT)
    annee_b = make_academic_year(db_session, ecole_b)
    niveau_b = make_level(db_session, ecole_b)
    classe_b = make_classroom(db_session, ecole_b, annee_b, niveau_b)
    eleve_b = make_student(db_session, ecole_b, annee_b)
    inscription_b = make_enrollment(db_session, ecole_b, eleve_b, annee_b, classe_b)
    make_student_fee(db_session, ecole_a.id, inscription_a, amount_due=100)
    make_student_fee(db_session, ecole_b.id, inscription_b, amount_due=100)
    db_session.commit()

    entetes_a = _entetes(client, comptable_a.email, "motdepasse123")
    entetes_b = _entetes(client, comptable_b.email, "motdepasse123")
    for entetes, inscription in ((entetes_a, inscription_a), (entetes_b, inscription_b)):
        reponse = client.post(
            "/api/v1/payments",
            headers={**entetes, "Idempotency-Key": uuid.uuid4().hex},
            json={
                "enrollment_id": str(inscription.id),
                "amount": 50,
                "method": "cash",
                "payer_name": "Parent",
            },
        )
        assert reponse.status_code == 201, reponse.text
        assert reponse.json()["receipt_number"] == "R-2026-000001"


def test_deux_paiements_concurrents_sans_trou_ni_double_imputation(
    db_session: Session,
) -> None:
    """Deux paiements simultanés sur la même échéance restent cohérents (RG2, RG5)."""
    _ecole, comptable, _directeur, inscription, _ = _installation(db_session)
    fee = make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    school_id = inscription.school_id
    enrollment_id = inscription.id
    user_id = comptable.id
    fee_id = fee.id
    db_session.commit()
    moteur = create_engine(os.environ["DATABASE_URL"], poolclass=NullPool)

    def payer(montant: int) -> None:
        with Session(moteur) as session:
            resultat, _ = create_payment(
                session,
                school_id=school_id,
                user_id=user_id,
                key=f"conc-{uuid.uuid4().hex}",
                payload=PaymentCreate(
                    enrollment_id=enrollment_id,
                    amount=montant,
                    method="cash",
                    payer_name="Parent",
                ),
            )
            assert resultat.receipt_number.startswith("R-2026-")
            session.commit()

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(payer, [60, 40]))
    finally:
        moteur.dispose()

    db_session.expire_all()
    assert db_session.get(type(fee), fee_id).amount_paid == 100
    numeros = [recu.number for recu in db_session.scalars(select(Receipt)).all()]
    assert len(numeros) == 2 and len(set(numeros)) == 2
    assert sorted(numeros) == ["R-2026-000001", "R-2026-000002"]
    total = sum(
        montant
        for (montant,) in db_session.execute(
            select(PaymentAllocation.amount).join(
                Payment, Payment.id == PaymentAllocation.payment_id
            )
        ).all()
    )
    assert total == 100


def test_date_paid_at_naive_est_normalisée_en_utc(client: TestClient, db_session: Session) -> None:
    """Les dates naïves sont stockées en UTC pour éviter les écarts de clôture."""
    _ecole, comptable, _directeur, inscription, _ = _installation(db_session)
    make_student_fee(db_session, inscription.school_id, inscription, amount_due=100)
    db_session.commit()
    entetes = _entetes(client, comptable.email, "motdepasse123")
    demain = (datetime.now(UTC) + timedelta(days=1)).date().isoformat()
    reponse = client.post(
        "/api/v1/payments",
        headers={**entetes, "Idempotency-Key": uuid.uuid4().hex},
        json={
            "enrollment_id": str(inscription.id),
            "amount": 100,
            "method": "cash",
            "payer_name": "Parent",
            "paid_at": f"{demain}T10:00:00",
        },
    )
    assert reponse.status_code == 201, reponse.text
    date_payment = datetime.fromisoformat(reponse.json()["paid_at"].replace("Z", "+00:00"))
    assert date_payment.tzinfo is not None
    assert date_payment.utcoffset().total_seconds() == 0
    assert date_payment.date().isoformat() == demain
