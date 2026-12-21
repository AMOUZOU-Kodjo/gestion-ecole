"""Jeu de données de démonstration, créé uniquement sur commande explicite."""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.finance import PaymentMethod
from app.core.roles import Role
from app.core.security import hash_password
from app.models.academic import AcademicYear, Classroom, Level
from app.models.fees import FeeSchedule, FeeScheduleLine, FeeType
from app.models.followup import ReminderTemplate
from app.models.guardian import Guardian, StudentGuardian
from app.models.school import School
from app.models.student import Enrollment, Student
from app.models.user import User
from app.schemas.payments import PaymentCreate
from app.services import fees, payments

NOM_ECOLE = "École Démo"
MOT_DE_PASSE_DEMO = "Demo2026!"
MONTANTS_TRANCHES = (100_000, 50_000, 50_000)
CLE_PAIEMENT_DEMO = "seed-demo-paiement-1"


def _utilisateur(
    db: Session,
    school: School,
    *,
    role: Role,
    nom: str,
    email: str,
    telephone: str,
) -> User:
    user = User(
        school_id=school.id,
        full_name=nom,
        email=email,
        phone=telephone,
        password_hash=hash_password(MOT_DE_PASSE_DEMO),
        role=role,
    )
    db.add(user)
    db.flush()
    return user


def seed_demo(db: Session) -> bool:
    """Créer un jeu de démonstration idempotent ; `False` si déjà présent."""
    if db.scalar(select(School).where(School.name == NOM_ECOLE)) is not None:
        return False

    school = School(
        name=NOM_ECOLE,
        address="Lomé, Togo",
        phone="+22890000000",
        receipt_header="École Démo — reçu de paiement",
    )
    db.add(school)
    db.flush()

    _utilisateur(
        db,
        school,
        role=Role.DIRECTOR,
        nom="Directeur Démo",
        email="demo-directeur@exemple.tg",
        telephone="90000001",
    )
    comptable = _utilisateur(
        db,
        school,
        role=Role.ACCOUNTANT,
        nom="Comptable Démo",
        email="demo-comptable@exemple.tg",
        telephone="90000002",
    )
    _utilisateur(
        db,
        school,
        role=Role.SECRETARY,
        nom="Secrétaire Démo",
        email="demo-secretaire@exemple.tg",
        telephone="90000003",
    )
    _utilisateur(
        db,
        school,
        role=Role.TEACHER,
        nom="Enseignant Démo",
        email="demo-enseignant@exemple.tg",
        telephone="90000004",
    )
    _utilisateur(
        db,
        school,
        role=Role.PARENT,
        nom="Parent Démo",
        email="demo-parent@exemple.tg",
        telephone="90000005",
    )

    annee = AcademicYear(
        school_id=school.id,
        label="2026-2027",
        start_date=date(2026, 9, 1),
        end_date=date(2027, 6, 30),
        is_current=True,
    )
    db.add(annee)
    db.flush()

    niveau = Level(school_id=school.id, name="6e", position=1)
    db.add(niveau)
    db.flush()
    classe = Classroom(
        school_id=school.id,
        academic_year_id=annee.id,
        level_id=niveau.id,
        name="6e A",
        capacity=30,
    )
    db.add(classe)
    db.flush()

    type_frais = FeeType(school_id=school.id, name="Scolarité", code="SCOLARITE")
    db.add(type_frais)
    db.flush()
    bareme = FeeSchedule(
        school_id=school.id,
        academic_year_id=annee.id,
        level_id=niveau.id,
        fee_type_id=type_frais.id,
        total_amount=sum(MONTANTS_TRANCHES),
    )
    db.add(bareme)
    db.flush()
    for rang, (montant, echeance) in enumerate(
        zip(
            MONTANTS_TRANCHES, (date(2026, 10, 1), date(2026, 12, 1), date(2027, 2, 1)), strict=True
        )
    ):
        db.add(
            FeeScheduleLine(
                school_id=school.id,
                fee_schedule_id=bareme.id,
                rank=rang,
                due_date=echeance,
                amount=montant,
            )
        )
    db.flush()

    gardien = Guardian(
        school_id=school.id,
        full_name="Parent Démo",
        phone="90100001",
        is_whatsapp=True,
        email="demo-parent@exemple.tg",
    )
    db.add(gardien)
    db.flush()

    inscriptions: list[Enrollment] = []
    for index, (nom, prenom) in enumerate(
        (("Koffi", "Ama"), ("Amouzou", "Kodjo"), ("Doe", "Afi")), start=1
    ):
        eleve = Student(
            school_id=school.id,
            academic_year_id=annee.id,
            matricule=f"2026-{index:04d}",
            last_name=nom,
            first_name=prenom,
            birth_date=date(2015, index, 1),
        )
        db.add(eleve)
        db.flush()
        inscription = Enrollment(
            school_id=school.id,
            student_id=eleve.id,
            academic_year_id=annee.id,
            classroom_id=classe.id,
        )
        db.add(inscription)
        db.flush()
        inscriptions.append(inscription)
        db.add(
            StudentGuardian(
                school_id=school.id,
                student_id=eleve.id,
                guardian_id=gardien.id,
                relationship="Parent",
                is_primary=index == 1,
            )
        )
        fees.generate_fees(db, inscription, school.id)

    db.add(
        ReminderTemplate(
            school_id=school.id,
            name="Relance standard",
            body=(
                "Bonjour {nom_parent}, le solde de {nom_eleve} est de {montant} FCFA "
                "(echeance du {echeance}). Merci de votre retour. - {ecole}"
            ),
        )
    )
    db.flush()

    paiement = PaymentCreate(
        enrollment_id=inscriptions[0].id,
        amount=50_000,
        method=PaymentMethod.CASH,
        payer_name="Parent Démo",
        paid_at=datetime.now(UTC),
    )
    payments.create_payment(
        db,
        school_id=school.id,
        user_id=comptable.id,
        key=CLE_PAIEMENT_DEMO,
        payload=paiement,
        ip=None,
    )
    db.commit()
    return True
