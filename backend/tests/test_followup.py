"""Tests du jalon M5 : impayés, relances, promesses, dashboard et exports."""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.followup import DashboardPeriod
from app.core.roles import Role
from app.core.structure import StudentFeeStatus
from app.schemas.payments import PaymentCreate
from app.services.followup import normalize_phone, period_bounds
from app.services.payments import create_payment
from tests.factories import (
    link_guardian,
    make_academic_year,
    make_classroom,
    make_enrollment,
    make_guardian,
    make_level,
    make_school,
    make_student,
    make_student_fee,
    make_user,
)


@dataclass
class Installation:
    ecole: object
    directeur: object
    comptable: object
    secretaire: object
    annee: object
    niveau: object
    classe: object
    eleve: object
    inscription: object


def _installation(db: Session) -> Installation:
    ecole = make_school(db)
    directeur = make_user(db, ecole, Role.DIRECTOR)
    comptable = make_user(db, ecole, Role.ACCOUNTANT)
    secretaire = make_user(db, ecole, Role.SECRETARY)
    annee = make_academic_year(db, ecole)
    niveau = make_level(db, ecole)
    classe = make_classroom(db, ecole, annee, niveau)
    eleve = make_student(db, ecole, annee, last_name="Koffi", first_name="Abla")
    inscription = make_enrollment(db, ecole, eleve, annee, classe)
    return Installation(
        ecole, directeur, comptable, secretaire, annee, niveau, classe, eleve, inscription
    )


def _entetes(client: TestClient, identifiant: str) -> dict[str, str]:
    connexion = client.post(
        "/api/v1/auth/login", json={"identifier": identifiant, "password": "motdepasse123"}
    )
    assert connexion.status_code == 200, connexion.text
    return {"Authorization": f"Bearer {connexion.json()['access_token']}"}


def _payer(db: Session, installation: Installation, montant: int) -> None:
    create_payment(
        db,
        school_id=installation.ecole.id,
        user_id=installation.comptable.id,
        key=uuid.uuid4().hex,
        payload=PaymentCreate(
            enrollment_id=installation.inscription.id,
            amount=montant,
            method="cash",
            payer_name="Parent",
        ),
    )
    db.commit()


def test_normalisation_numero_togolais() -> None:
    """Le lien wa.me utilise toujours l'indicatif 228 et 8 chiffres locaux."""
    assert normalize_phone("90 11 22 33") == "22890112233"
    assert normalize_phone("+228 90 11 22 33") == "22890112233"
    assert normalize_phone("0022890112233") == "22890112233"
    with pytest.raises(ApiError) as capture:
        normalize_phone("123")
    assert capture.value.code == "INVALID_PHONE"


def test_periodes_calendaires() -> None:
    """Semaine lundi→dimanche et mois civil (décision M5)."""
    jeudi = date(2026, 12, 17)
    assert period_bounds(DashboardPeriod.DAY, jeudi) == (jeudi, jeudi)
    assert period_bounds(DashboardPeriod.WEEK, jeudi) == (date(2026, 12, 14), date(2026, 12, 20))
    assert period_bounds(DashboardPeriod.MONTH, jeudi) == (date(2026, 12, 1), date(2026, 12, 31))


def test_overdue_filtre_anciennete_montant_et_tri(client: TestClient, db_session: Session) -> None:
    """F6.1/RG4 : seules les échéances échues et non soldées apparaissent."""
    inst = _installation(db_session)
    ancienne = make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        amount_due=100,
        due_date=date.today() - timedelta(days=10),
    )
    recente = make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        label="Tranche 2",
        amount_due=50,
        due_date=date.today() - timedelta(days=2),
    )
    future = make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        label="Tranche 3",
        amount_due=25,
        due_date=date.today() + timedelta(days=5),
    )
    db_session.commit()
    h = _entetes(client, inst.comptable.email)

    reponse = client.get("/api/v1/overdue", headers=h)
    assert reponse.status_code == 200, reponse.text
    lignes = reponse.json()["items"]
    assert [ligne["fee_id"] for ligne in lignes] == [str(ancienne.id), str(recente.id)]
    assert lignes[0]["days_late"] == 10 and lignes[0]["balance"] == 100

    filtre = client.get(
        "/api/v1/overdue",
        headers=h,
        params={"min_days_late": 5, "min_amount": 80, "sort": "balance", "order": "asc"},
    )
    assert filtre.status_code == 200
    assert [ligne["fee_id"] for ligne in filtre.json()["items"]] == [str(ancienne.id)]

    par_classe = client.get(
        "/api/v1/overdue",
        headers=h,
        params={"classroom_id": str(inst.classe.id), "level_id": str(inst.niveau.id)},
    )
    assert par_classe.status_code == 200 and par_classe.json()["total"] == 2
    assert str(future.id) not in [ligne["fee_id"] for ligne in par_classe.json()["items"]]


def test_modele_message_valide_et_variables(client: TestClient, db_session: Session) -> None:
    """F6.3 : seules les cinq variables documentées sont acceptées."""
    inst = _installation(db_session)
    db_session.commit()
    h = _entetes(client, inst.directeur.email)

    invalide = client.post(
        "/api/v1/reminder-templates",
        headers=h,
        json={"name": "Mauvais", "body": "Bonjour {solde}"},
    )
    assert invalide.status_code == 422
    valide = client.post(
        "/api/v1/reminder-templates",
        headers=h,
        json={
            "name": "Rappel",
            "body": "{nom_parent} : {nom_eleve} doit {montant} FCFA au {echeance}, {ecole}",
        },
    )
    assert valide.status_code == 201, valide.text
    template_id = valide.json()["id"]

    make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        amount_due=75,
        due_date=date(2026, 10, 1),
    )
    guardian = make_guardian(db_session, inst.ecole, full_name="Mère Abla", phone="90112233")
    link_guardian(db_session, inst.ecole, inst.eleve, guardian)
    db_session.commit()

    reponse = client.post(
        "/api/v1/reminders/prepare",
        headers=h,
        json={"student_ids": [str(inst.eleve.id)], "template_id": template_id},
    )
    assert reponse.status_code == 201, reponse.text
    relance = reponse.json()[0]
    assert "Mère Abla" in relance["body"] and "75 FCFA" in relance["body"]
    assert "01/10/2026" in relance["body"] and "École Test" in relance["body"]
    assert relance["whatsapp_url"].startswith("https://wa.me/22890112233?text=")
    assert parse_qs(urlparse(relance["whatsapp_url"]).query)["text"][0] == relance["body"]


def test_relance_brouillon_modifiable_puis_confirmee(
    client: TestClient, db_session: Session
) -> None:
    """RG11 : PATCH pendant `pending`, puis verrouillage après `mark-sent`."""
    inst = _installation(db_session)
    make_student_fee(db_session, inst.ecole.id, inst.inscription, amount_due=40)
    guardian = make_guardian(db_session, inst.ecole, full_name="Père", phone="123")
    link_guardian(db_session, inst.ecole, inst.eleve, guardian)
    db_session.commit()
    h = _entetes(client, inst.comptable.email)

    preparee = client.post(
        "/api/v1/reminders/prepare",
        headers=h,
        json={"student_ids": [str(inst.eleve.id)], "channel": "sms"},
    )
    assert preparee.status_code == 201, preparee.text
    relance = preparee.json()[0]
    assert relance["status"] == "pending" and relance["guardian_phone"] is None
    assert "Père" in relance["body"] and relance["whatsapp_url"] is None

    modifiee = client.patch(
        f"/api/v1/reminders/{relance['id']}",
        headers=h,
        json={"body": "Nouveau texte pour {nom_eleve}"},
    )
    assert modifiee.status_code == 200, modifiee.text
    assert modifiee.json()["body"] == "Nouveau texte pour Koffi Abla"

    envoyee = client.post(f"/api/v1/reminders/{relance['id']}/mark-sent", headers=h)
    assert envoyee.status_code == 200 and envoyee.json()["status"] == "sent"
    assert (
        client.patch(
            f"/api/v1/reminders/{relance['id']}", headers=h, json={"body": "Trop tard"}
        ).status_code
        == 409
    )

    file_attente = client.get("/api/v1/reminders", headers=h, params={"status": "pending"})
    assert file_attente.json()["total"] == 0


def test_relances_groupees_par_filtres_sans_liste(client: TestClient, db_session: Session) -> None:
    """F6.5 : sans `student_ids`, les filtres d'impayés sélectionnent les élèves."""
    inst = _installation(db_session)
    eleve2 = make_student(db_session, inst.ecole, inst.annee, last_name="Doe", first_name="-Yao")
    inscription2 = make_enrollment(db_session, inst.ecole, eleve2, inst.annee, inst.classe)
    make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        amount_due=100,
        due_date=date.today() - timedelta(days=20),
    )
    make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        label="Petite échéance",
        amount_due=30,
        due_date=date.today() - timedelta(days=15),
    )
    make_student_fee(
        db_session,
        inst.ecole.id,
        inscription2,
        amount_due=90,
        due_date=date.today() - timedelta(days=15),
    )
    db_session.commit()
    h = _entetes(client, inst.directeur.email)

    reponse = client.post(
        "/api/v1/reminders/prepare",
        headers=h,
        json={"min_days_late": 10, "min_amount": 50},
    )
    assert reponse.status_code == 201, reponse.text
    relances = reponse.json()
    assert len(relances) == 2
    assert sum("100 FCFA" in r["body"] for r in relances) == 1
    assert sum("90 FCFA" in r["body"] for r in relances) == 1


def test_promesse_rappel_et_cloture_manuelle(client: TestClient, db_session: Session) -> None:
    """F6.6 : rappel à la date promise, clôture explicite sans rapprochement."""
    inst = _installation(db_session)
    db_session.commit()
    h = _entetes(client, inst.comptable.email)
    hier = date.today() - timedelta(days=1)

    creation = client.post(
        "/api/v1/payment-promises",
        headers=h,
        json={
            "student_id": str(inst.eleve.id),
            "promised_date": hier.isoformat(),
            "amount": 500,
            "note": "Promesse orale",
        },
    )
    assert creation.status_code == 201, creation.text
    promesse = creation.json()
    assert promesse["status"] == "pending"

    rappels = client.get("/api/v1/payment-promises", headers=h, params={"due_only": "true"})
    assert rappels.json()["total"] == 1

    cloture = client.post(
        f"/api/v1/payment-promises/{promesse['id']}/close",
        headers=h,
        json={"status": "fulfilled"},
    )
    assert cloture.status_code == 200 and cloture.json()["status"] == "fulfilled"
    assert (
        client.get("/api/v1/payment-promises", headers=h, params={"due_only": "true"}).json()[
            "total"
        ]
        == 0
    )
    assert (
        client.patch(
            f"/api/v1/payment-promises/{promesse['id']}", headers=h, json={"amount": 600}
        ).status_code
        == 409
    )


def test_situation_eleve_complet_et_formats(client: TestClient, db_session: Session) -> None:
    """F6.2/F7.2 : soldes, historique et export de la situation par élève."""
    inst = _installation(db_session)
    make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        amount_due=100,
        due_date=date(2026, 10, 1),
    )
    _payer(db_session, inst, 60)
    guardian = make_guardian(db_session, inst.ecole, phone="90112233")
    link_guardian(db_session, inst.ecole, inst.eleve, guardian)
    db_session.commit()
    h = _entetes(client, inst.directeur.email)

    etat = client.get(f"/api/v1/students/{inst.eleve.id}/statement", headers=h)
    assert etat.status_code == 200, etat.text
    situation = etat.json()
    assert situation["total_due"] == 100 and situation["total_paid"] == 60
    assert situation["balance"] == 40 and situation["overdue_amount"] == 40
    assert situation["fees"][0]["balance"] == 40
    assert situation["payments"][0]["receipt_number"].startswith("R-")
    assert situation["classroom_name"] == inst.classe.name

    for fmt, debut in (("csv", b"Matricule"), ("xlsx", b"PK"), ("pdf", b"%PDF")):
        fichier = client.get(
            f"/api/v1/students/{inst.eleve.id}/statement",
            headers=h,
            params={"format": fmt},
        )
        assert fichier.status_code == 200, fichier.text[:200]
        assert fichier.content.startswith(debut)
        assert "attachment" in fichier.headers["content-disposition"]


def test_dashboard_attendu_encaisse_impaye_et_taux(client: TestClient, db_session: Session) -> None:
    """F7.1 : 100 attendus, 60 encaissés, 40 impayés, taux 60 %."""
    inst = _installation(db_session)
    make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        amount_due=100,
        due_date=date(2026, 10, 1),
    )
    _payer(db_session, inst, 60)
    # Une remise supérieure à l'échéance ne rend pas l'attendu négatif (données M3 réelles).
    petite = make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        label="Petite échéance",
        amount_due=2,
        due_date=date(2026, 11, 1),
    )
    petite.discount_amount = 3
    db_session.commit()
    h = _entetes(client, inst.directeur.email)

    synthese = client.get("/api/v1/dashboard/summary", headers=h, params={"period": "month"})
    assert synthese.status_code == 200, synthese.text
    donnees = synthese.json()
    assert donnees["expected_amount"] == 100
    assert donnees["collected_amount"] == 60
    assert donnees["outstanding_amount"] == 40
    assert donnees["recovery_rate"] == 60.0
    assert donnees["collected_today"] == 60
    assert donnees["largest_overdue"][0]["amount"] == 40
    classes = {ligne["name"]: ligne for ligne in donnees["by_classroom"]}
    assert classes[inst.classe.name]["recovery_rate"] == 60.0
    assert donnees["by_level"][0]["expected_amount"] == 100

    detail = client.get("/api/v1/dashboard/by-classroom", headers=h, params={"period": "week"})
    assert detail.status_code == 200 and len(detail.json()["rows"]) == 1


def test_exports_paiements_et_impayes_trois_formats(
    client: TestClient, db_session: Session
) -> None:
    """F7.2 : les trois formats sont téléchargés pour les deux exports."""
    inst = _installation(db_session)
    make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        amount_due=100,
        due_date=date(2026, 10, 1),
    )
    _payer(db_session, inst, 40)
    db_session.commit()
    h = _entetes(client, inst.comptable.email)

    for route, debut in (("payments", b"Date"), ("overdue", b"Matricule")):
        for fmt, magic in (("csv", debut), ("xlsx", b"PK"), ("pdf", b"%PDF")):
            reponse = client.get(f"/api/v1/exports/{route}", headers=h, params={"format": fmt})
            assert reponse.status_code == 200, reponse.text[:200]
            assert reponse.content.startswith(magic)
            assert f".{fmt}" in reponse.headers["content-disposition"]


def test_roles_lecture_et_ecriture(client: TestClient, db_session: Session) -> None:
    """Lecture directeur/comptable/secrétaire ; écriture directeur/comptable."""
    inst = _installation(db_session)
    db_session.commit()
    corps = {
        "student_id": str(inst.eleve.id),
        "promised_date": date.today().isoformat(),
        "amount": 10,
    }

    assert (
        client.get("/api/v1/overdue", headers=_entetes(client, inst.secretaire.email)).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/payment-promises", headers=_entetes(client, inst.secretaire.email), json=corps
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/payment-promises", headers=_entetes(client, inst.comptable.email), json=corps
        ).status_code
        == 201
    )

    enseignant = make_user(db_session, inst.ecole, Role.TEACHER)
    db_session.commit()
    assert (
        client.get("/api/v1/overdue", headers=_entetes(client, enseignant.email)).status_code == 403
    )


def test_school_id_forge_refuse(client: TestClient, db_session: Session) -> None:
    """Un champ `school_id` forgé est rejeté en 422, comme dans les jalons précédents."""
    inst = _installation(db_session)
    db_session.commit()
    h = _entetes(client, inst.directeur.email)

    reponse = client.post(
        "/api/v1/payment-promises",
        headers=h,
        json={
            "student_id": str(inst.eleve.id),
            "promised_date": date.today().isoformat(),
            "amount": 10,
            "school_id": str(uuid.uuid4()),
        },
    )
    assert reponse.status_code == 422
    assert reponse.json()["error"]["code"] == "VALIDATION_ERROR"


def test_annulation_influe_sur_impaye_et_dashboard(client: TestClient, db_session: Session) -> None:
    """RG6/RG7 : l'annulation restaure le solde sans supprimer l'écriture."""
    inst = _installation(db_session)
    fee = make_student_fee(
        db_session,
        inst.ecole.id,
        inst.inscription,
        amount_due=100,
        due_date=date.today() - timedelta(days=3),
    )
    _payer(db_session, inst, 100)
    db_session.commit()
    h = _entetes(client, inst.directeur.email)
    paiement = client.get("/api/v1/payments", headers=h).json()["items"][0]

    demande = client.post(
        f"/api/v1/payments/{paiement['id']}/cancellation-requests",
        headers=h,
        json={"reason": "Erreur de saisie"},
    )
    assert demande.status_code == 201
    approbation = client.post(
        f"/api/v1/cancellation-requests/{demande.json()['id']}/approve", headers=h, json={}
    )
    assert approbation.status_code == 200

    db_session.expire_all()
    assert db_session.get(type(fee), fee.id).status == StudentFeeStatus.UNPAID
    assert db_session.get(type(fee), fee.id).amount_paid == 0
    impayes = client.get("/api/v1/overdue", headers=h)
    assert impayes.json()["total"] == 1 and impayes.json()["items"][0]["balance"] == 100
    synthese = client.get("/api/v1/dashboard/summary", headers=h)
    assert synthese.json()["collected_today"] == 0


def test_horodatage_naive_normalise_dans_les_filtres(
    client: TestClient, db_session: Session
) -> None:
    """Les paiements naïfs sont stockés en UTC et comptés dans la bonne période."""
    inst = _installation(db_session)
    make_student_fee(db_session, inst.ecole.id, inst.inscription, amount_due=20)
    create_payment(
        db_session,
        school_id=inst.ecole.id,
        user_id=inst.comptable.id,
        key=uuid.uuid4().hex,
        payload=PaymentCreate(
            enrollment_id=inst.inscription.id,
            amount=20,
            method="cash",
            payer_name="Parent",
            paid_at=datetime.now(UTC).replace(tzinfo=None),
        ),
    )
    db_session.commit()
    h = _entetes(client, inst.directeur.email)
    synthese = client.get("/api/v1/dashboard/summary", headers=h, params={"period": "day"})
    assert synthese.json()["collected_today"] == 20
