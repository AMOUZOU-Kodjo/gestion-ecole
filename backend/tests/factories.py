"""Fabriques de données pour les tests."""

import uuid
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.roles import Role
from app.core.security import hash_password
from app.core.structure import StudentFeeStatus
from app.models.academic import AcademicYear, Classroom, Level
from app.models.fees import FeeSchedule, FeeScheduleLine, FeeType, StudentFee
from app.models.guardian import Guardian, StudentGuardian
from app.models.school import School
from app.models.student import Enrollment, Student
from app.models.user import User

MOT_DE_PASSE = "motdepasse123"


def make_school(db: Session, name: str = "École Test") -> School:
    """Créer une école."""
    school = School(name=name, address="Lomé", phone="+22800000000")
    db.add(school)
    db.flush()
    return school


def make_user(
    db: Session,
    school: School | None,
    role: Role = Role.DIRECTOR,
    *,
    email: str | None = None,
    phone: str | None = None,
    password: str = MOT_DE_PASSE,
) -> User:
    """Créer un utilisateur actif avec des identifiants uniques."""
    suffix = uuid.uuid4().hex[:8]
    digits = str(uuid.uuid4().int % 100_000_000).zfill(8)
    user = User(
        school_id=school.id if school is not None else None,
        full_name=f"Utilisateur {role.value}",
        email=email or f"utilisateur{suffix}@exemple.tg",
        phone=phone or f"9{digits[:7]}",
        password_hash=hash_password(password),
        role=role,
    )
    db.add(user)
    db.flush()
    return user


def make_academic_year(
    db: Session,
    school: School,
    *,
    label: str | None = None,
    start: date = date(2026, 9, 1),
    is_current: bool = True,
) -> AcademicYear:
    """Créer une année scolaire ouverte."""
    suffix = uuid.uuid4().hex[:4]
    year = AcademicYear(
        school_id=school.id,
        label=label or f"{start.year}-{start.year + 1}-{suffix}",
        start_date=start,
        end_date=date(start.year + 1, 6, 30),
        is_current=is_current,
    )
    db.add(year)
    db.flush()
    return year


def make_level(db: Session, school: School, *, name: str | None = None) -> Level:
    """Créer un niveau avec une position unique."""
    suffix = uuid.uuid4().hex[:6]
    level = Level(
        school_id=school.id,
        name=name or f"Niveau {suffix}",
        position=uuid.uuid4().int % 100_000,
    )
    db.add(level)
    db.flush()
    return level


def make_classroom(
    db: Session, school: School, year: AcademicYear, level: Level, *, name: str | None = None
) -> Classroom:
    """Créer une classe."""
    classroom = Classroom(
        school_id=school.id,
        academic_year_id=year.id,
        level_id=level.id,
        name=name or uuid.uuid4().hex[:8],
        capacity=30,
    )
    db.add(classroom)
    db.flush()
    return classroom


def make_student(
    db: Session,
    school: School,
    year: AcademicYear,
    *,
    matricule: str | None = None,
    last_name: str = "Doe",
    first_name: str = "Koffi",
) -> Student:
    """Créer un élève ; le matricule est unique par défaut."""
    student = Student(
        school_id=school.id,
        academic_year_id=year.id,
        matricule=matricule or f"TEST-{uuid.uuid4().hex[:8]}",
        last_name=last_name,
        first_name=first_name,
        birth_date=date(2015, 1, 1),
    )
    db.add(student)
    db.flush()
    return student


def make_enrollment(
    db: Session,
    school: School,
    student: Student,
    year: AcademicYear,
    classroom: Classroom,
) -> Enrollment:
    """Inscrire un élève dans une classe."""
    enrollment = Enrollment(
        school_id=school.id,
        student_id=student.id,
        academic_year_id=year.id,
        classroom_id=classroom.id,
    )
    db.add(enrollment)
    db.flush()
    return enrollment


def make_fee_type(db: Session, school: School, *, code: str | None = None) -> FeeType:
    """Créer un type de frais."""
    fee_type = FeeType(
        school_id=school.id,
        name="Scolarité",
        code=code or f"SCOL-{uuid.uuid4().hex[:6]}",
    )
    db.add(fee_type)
    db.flush()
    return fee_type


def make_fee_schedule(
    db: Session,
    school: School,
    year: AcademicYear,
    level: Level,
    fee_type: FeeType,
    *,
    amounts: tuple[int, ...] = (100, 100, 1),
) -> FeeSchedule:
    """Créer un barème avec une tranche par montant fourni."""
    schedule = FeeSchedule(
        school_id=school.id,
        academic_year_id=year.id,
        level_id=level.id,
        fee_type_id=fee_type.id,
        total_amount=sum(amounts),
    )
    db.add(schedule)
    db.flush()
    for rank, amount in enumerate(amounts):
        db.add(
            FeeScheduleLine(
                school_id=school.id,
                fee_schedule_id=schedule.id,
                rank=rank,
                due_date=date(2026, 10, 1) + timedelta(days=30 * rank),
                amount=amount,
            )
        )
    db.flush()
    return schedule


def make_student_fee(
    db: Session,
    school: School | uuid.UUID,
    enrollment: Enrollment,
    *,
    label: str = "Tranche 1",
    amount_due: int = 100,
    due_date: date = date(2026, 10, 1),
) -> StudentFee:
    """Créer une échéance complète (type, barème, ligne), sans passer par l'API M3."""
    ecole = db.get(School, school) if isinstance(school, uuid.UUID) else school
    annee = db.get(AcademicYear, enrollment.academic_year_id)
    assert ecole is not None and annee is not None
    type_frais = make_fee_type(db, ecole)
    niveau = make_level(db, ecole)
    bareme = FeeSchedule(
        school_id=ecole.id,
        academic_year_id=annee.id,
        level_id=niveau.id,
        fee_type_id=type_frais.id,
        total_amount=amount_due,
    )
    db.add(bareme)
    db.flush()
    ligne = FeeScheduleLine(
        school_id=ecole.id,
        fee_schedule_id=bareme.id,
        rank=0,
        due_date=due_date,
        amount=amount_due,
    )
    db.add(ligne)
    db.flush()
    fee = StudentFee(
        school_id=ecole.id,
        enrollment_id=enrollment.id,
        fee_type_id=type_frais.id,
        fee_schedule_line_id=ligne.id,
        label=label,
        due_date=due_date,
        amount_due=amount_due,
        amount_paid=0,
        status=StudentFeeStatus.UNPAID,
    )
    db.add(fee)
    db.flush()
    return fee


def make_guardian(
    db: Session, school: School, *, full_name: str = "Parent Test", phone: str | None = None
) -> Guardian:
    """Créer un parent avec un numéro togolais à 8 chiffres."""
    guardian = Guardian(
        school_id=school.id,
        full_name=full_name,
        phone=phone or f"9{uuid.uuid4().int % 10_000_000:07d}",
        is_whatsapp=True,
    )
    db.add(guardian)
    db.flush()
    return guardian


def link_guardian(
    db: Session,
    school: School,
    student: Student,
    guardian: Guardian,
    *,
    is_primary: bool = True,
) -> StudentGuardian:
    """Lier un parent à un élève."""
    lien = StudentGuardian(
        school_id=school.id,
        student_id=student.id,
        guardian_id=guardian.id,
        relationship="Parent",
        is_primary=is_primary,
    )
    db.add(lien)
    db.flush()
    return lien
