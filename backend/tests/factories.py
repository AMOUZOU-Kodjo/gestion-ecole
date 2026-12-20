"""Fabriques de données pour les tests."""

import uuid
from datetime import date

from sqlalchemy.orm import Session

from app.core.roles import Role
from app.core.security import hash_password
from app.models.academic import AcademicYear, Classroom, Level
from app.models.guardian import Guardian
from app.models.school import School
from app.models.student import Student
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


def make_guardian(
    db: Session, school: School, *, full_name: str = "Parent Test", phone: str | None = None
) -> Guardian:
    """Créer un parent avec un numéro unique."""
    guardian = Guardian(
        school_id=school.id,
        full_name=full_name,
        phone=phone or f"9{uuid.uuid4().int % 100_000_000:08d}"[:9],
        is_whatsapp=True,
    )
    db.add(guardian)
    db.flush()
    return guardian
