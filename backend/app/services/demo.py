"""Inscription démo self-service (30 jours)."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.finance import PaymentMethod
from app.core.roles import Role
from app.core.security import hash_password
from app.models.academic import AcademicYear, Classroom, Level
from app.models.fees import FeeSchedule, FeeScheduleLine, FeeType
from app.models.guardian import Guardian, StudentGuardian
from app.models.school import School
from app.models.student import Enrollment, MatriculeCounter, Student
from app.models.user import User
from app.schemas.payments import PaymentCreate
from app.services.accounts import ensure_student_account
from app.services.fees import generate_fees
from app.services.payments import create_payment

DEMO_DAYS = 30
DEMO_YEAR_LABEL = "2026-2027"
DEMO_YEAR_START = date(2026, 9, 1)
DEMO_YEAR_END = date(2027, 6, 30)

ROLE_LABELS: dict[Role, str] = {
    Role.DIRECTOR: "Directeur",
    Role.ACCOUNTANT: "Comptable",
    Role.SECRETARY: "Secrétaire",
    Role.TEACHER: "Enseignant",
    Role.PARENT: "Parent",
    Role.STUDENT: "Élève",
}


@dataclass(frozen=True)
class DemoAccount:
    role: Role
    full_name: str
    identifier: str
    password: str


def _normalize_phone(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = "".join(ch for ch in value if ch.isdigit() or ch == "+").strip()
    return cleaned or None


def _slug(value: str) -> str:
    allowed = []
    for char in value.lower():
        if char.isalnum():
            allowed.append(char)
        elif allowed and allowed[-1] != "-":
            allowed.append("-")
    slug = "".join(allowed).strip("-")
    return slug[:20] or "ecole"


def _unique_email(db: Session, base: str) -> str:
    email = base
    index = 2
    while db.scalar(select(User.id).where(User.email == email)) is not None:
        local, domain = base.split("@", 1)
        email = f"{local}+{index}@{domain}"
        index += 1
    return email


def _unique_phone(db: Session, base_digits: str) -> str:
    phone = f"+228{base_digits}"
    index = 0
    while db.scalar(select(User.id).where(User.phone == phone)) is not None:
        index += 1
        phone = f"+228{base_digits}{index}"
    return phone


def create_demo_signup(
    db: Session,
    *,
    school_name: str,
    school_address: str | None,
    school_phone: str | None,
    director_name: str,
    director_email: str,
    director_phone: str | None,
    password: str,
) -> tuple[School, User, list[DemoAccount], datetime]:
    """Créer une école en essai + comptes démo. Les identifiants sont renvoyés une seule fois."""
    email = director_email.strip().lower()
    phone = _normalize_phone(director_phone)
    condition = or_(User.email == email, User.phone == phone) if phone else User.email == email
    conflict = db.scalar(select(User).where(condition))
    if conflict is not None:
        raise ApiError(409, "ACCOUNT_EXISTS", "Un compte utilise déjà cet e-mail ou ce téléphone.")

    trial_ends_at = datetime.now(UTC) + timedelta(days=DEMO_DAYS)
    school = School(
        name=school_name.strip(),
        address=school_address.strip() if school_address else None,
        phone=_normalize_phone(school_phone),
        trial_ends_at=trial_ends_at,
    )
    db.add(school)
    db.flush()

    year = AcademicYear(
        school_id=school.id,
        label=DEMO_YEAR_LABEL,
        start_date=DEMO_YEAR_START,
        end_date=DEMO_YEAR_END,
        is_current=True,
    )
    db.add(year)

    accounts: list[DemoAccount] = []
    director = User(
        school_id=school.id,
        full_name=director_name.strip(),
        email=email,
        phone=phone,
        password_hash=hash_password(password),
        role=Role.DIRECTOR,
    )
    db.add(director)
    accounts.append(DemoAccount(Role.DIRECTOR, director.full_name, email, password))

    slug = _slug(school_name)
    # deterministic-ish but unique per school by using school id fragment
    suffix = school.id.hex[:6]
    role_specs = [
        (Role.ACCOUNTANT, "comptable", "9001"),
        (Role.SECRETARY, "secretaire", "9002"),
        (Role.TEACHER, "enseignant", "9003"),
        (Role.PARENT, "parent", "9004"),
    ]
    for role, local_part, phone_seed in role_specs:
        generated_password = secrets.token_urlsafe(9)
        demo_email = _unique_email(db, f"{local_part}.{slug}.{suffix}@demo.sukufe.local")
        demo_phone = _unique_phone(db, f"{phone_seed}{suffix[:4]}")
        user = User(
            school_id=school.id,
            full_name=f"{ROLE_LABELS[role]} Démo ({school.name})",
            email=demo_email,
            phone=demo_phone,
            password_hash=hash_password(generated_password),
            role=role,
        )
        db.add(user)
        accounts.append(DemoAccount(role, user.full_name, demo_email, generated_password))

    db.flush()
    _seed_demo_data(db, school, year, director)
    return school, director, accounts, trial_ends_at


def _seed_demo_data(db: Session, school: School, year: AcademicYear, director: User) -> None:
    """Peupler l'école démo avec des données réalistes (tableaux de bord fonctionnels)."""
    levels = []
    for position, name in enumerate(["CP", "CE1", "CE2", "CM1", "CM2", "6ème"], start=1):
        level = Level(school_id=school.id, name=name, position=position)
        db.add(level)
        levels.append(level)
    db.flush()

    classrooms: list[Classroom] = []
    for level in levels:
        classroom = Classroom(
            school_id=school.id,
            academic_year_id=year.id,
            level_id=level.id,
            name=f"{level.name} A",
            capacity=40,
        )
        db.add(classroom)
        classrooms.append(classroom)
    db.flush()

    fee_scolarite = FeeType(school_id=school.id, name="Scolarité", code="SCOL")
    fee_inscription = FeeType(school_id=school.id, name="Inscription", code="INSC")
    db.add_all([fee_scolarite, fee_inscription])
    db.flush()

    schedule_specs = [
        (
            fee_scolarite,
            90000,
            [
                (0, date(2026, 10, 15), 30000),
                (1, date(2026, 12, 15), 30000),
                (2, date(2027, 2, 15), 30000),
            ],
        ),
        (fee_inscription, 10000, [(0, date(2026, 9, 30), 10000)]),
    ]
    for level in levels:
        for fee_type, total, lines in schedule_specs:
            schedule = FeeSchedule(
                school_id=school.id,
                academic_year_id=year.id,
                level_id=level.id,
                fee_type_id=fee_type.id,
                total_amount=total,
            )
            db.add(schedule)
            db.flush()
            for rank, due_date, amount in lines:
                db.add(
                    FeeScheduleLine(
                        school_id=school.id,
                        fee_schedule_id=schedule.id,
                        rank=rank,
                        due_date=due_date,
                        amount=amount,
                    )
                )
    db.flush()

    first_names = [
        "Koffi",
        "Afi",
        "Kodjo",
        "Ama",
        "Yao",
        "Akossiwa",
        "Komla",
        "Essi",
        "Mawuli",
        "Abla",
        "Kossi",
        "Adjoa",
        "Kokou",
        "Afiwa",
        "Yawo",
        "Dela",
        "Sena",
        "Eyram",
        "Kafui",
        "Akouvi",
        "Edem",
        "Abra",
        "Foli",
        "Mawunyo",
    ]
    last_names = [
        "Mensah",
        "Adjovi",
        "Agbodjan",
        "Kouassi",
        "Lawson",
        "Atayi",
        "Dzogbema",
        "Tchalla",
        "Sossou",
        "Amegah",
        "Kpeglo",
        "Amouzou",
        "Gaba",
        "Dogbe",
        "Yovo",
        "Baka",
        "Koffi",
        "Tete",
        "Agbe",
        "Dovi",
        "Sewu",
        "Nayo",
        "Kpodo",
        "Anani",
    ]
    students: list[Student] = []
    for index in range(24):
        matricule = f"2026-{index + 1:04d}"
        student = Student(
            school_id=school.id,
            academic_year_id=year.id,
            matricule=matricule,
            last_name=last_names[index],
            first_name=first_names[index],
            sex="F" if index % 2 else "M",
        )
        db.add(student)
        students.append(student)
    db.add(MatriculeCounter(school_id=school.id, academic_year_id=year.id, next_value=25))
    db.flush()

    enrollments: list[Enrollment] = []
    for index, student in enumerate(students):
        classroom = classrooms[index % len(classrooms)]
        enrollment = Enrollment(
            school_id=school.id,
            student_id=student.id,
            academic_year_id=year.id,
            classroom_id=classroom.id,
        )
        db.add(enrollment)
        enrollments.append(enrollment)
    db.flush()

    for enrollment in enrollments:
        generate_fees(db, enrollment, school.id)
    db.flush()

    # Paiements : mélanger payés/partiels/en retard pour un tableau de bord vivant.
    now = datetime.now(UTC)
    payment_specs = [
        (0, 40000, "cash", now - timedelta(days=20)),
        (1, 10000, "mobile_money", now - timedelta(days=15)),
        (2, 90000, "cash", now - timedelta(days=10)),
        (3, 30000, "mobile_money", now - timedelta(days=7)),
        (4, 70000, "cash", now - timedelta(days=3)),
        (5, 20000, "cash", now - timedelta(days=2)),
        (6, 100000, "bank", now - timedelta(days=1)),
        (7, 15000, "mobile_money", now - timedelta(hours=6)),
        (8, 40000, "cash", now - timedelta(hours=2)),
        (9, 10000, "cash", now - timedelta(days=25)),
        (12, 50000, "mobile_money", now - timedelta(days=5)),
        (14, 25000, "cash", now - timedelta(days=12)),
    ]
    for offset, (idx, amount, method, paid_at) in enumerate(payment_specs, start=1):
        enrollment = enrollments[idx]
        payload = PaymentCreate(
            enrollment_id=enrollment.id,
            amount=amount,
            method=PaymentMethod(method),
            reference=f"DEMO-{offset:04d}" if method == "mobile_money" else None,
            paid_at=paid_at,
            payer_name=f"Parent {students[idx].last_name}",
            allow_advance=False,
        )
        create_payment(
            db,
            school_id=school.id,
            user_id=director.id,
            key=f"demo-seed-{school.id.hex[:8]}-{offset}",
            payload=payload,
            ip="demo-seed",
        )
    db.flush()

    # Lien parent démo -> quelques élèves (vue parent réaliste).
    parent_user = db.scalar(
        select(User).where(User.school_id == school.id, User.role == Role.PARENT)
    )
    if parent_user is not None:
        guardian = Guardian(
            school_id=school.id,
            full_name=parent_user.full_name,
            phone=parent_user.phone or f"+2289000{school.id.hex[:4]}",
            is_whatsapp=True,
            email=parent_user.email,
        )
        db.add(guardian)
        db.flush()
        for index, student in enumerate(students[:4]):
            db.add(
                StudentGuardian(
                    school_id=school.id,
                    student_id=student.id,
                    guardian_id=guardian.id,
                    relationship="Parent",
                    is_primary=index == 0,
                )
            )
        db.flush()

    # Compte élève démo (identifiant = matricule, mot de passe = NOM + matricule).
    if students:
        ensure_student_account(db, students[0])
        db.flush()


def _demo_bucket(now: datetime) -> str:
    # Se réinitialise toutes les 3 heures (bucket UTC).
    hour = (now.hour // 3) * 3
    return now.strftime(f"%Y%m%d-{hour:02d}")


def _demo_account_for_role(db: Session, school_id, role: Role) -> User:
    user = db.scalar(select(User).where(User.school_id == school_id, User.role == role))
    if user is None:
        raise ApiError(404, "DEMO_ACCOUNT_NOT_FOUND", "Compte démo introuvable.")
    return user


def create_instant_demo(
    db: Session, *, role: Role = Role.DIRECTOR
) -> tuple[School, User, datetime]:
    """Créer/réutiliser une école démo one-click (données réinitialisées toutes les 3h)."""
    allowed = {
        Role.DIRECTOR,
        Role.ACCOUNTANT,
        Role.SECRETARY,
        Role.TEACHER,
        Role.PARENT,
        Role.STUDENT,
    }
    if role not in allowed:
        raise ApiError(422, "INVALID_ROLE", "Rôle de démo invalide.")
    now = datetime.now(UTC)
    bucket = _demo_bucket(now)
    director_email = f"demo.directeur.{bucket}@demo.sukufe.local"
    existing = db.scalar(select(User).where(User.email == director_email))
    if existing is not None and existing.school_id is not None:
        school = db.get(School, existing.school_id)
        if school is not None:
            trial_ends_at = school.trial_ends_at or (now + timedelta(days=DEMO_DAYS))
            return school, _demo_account_for_role(db, school.id, role), trial_ends_at

    school_name = f"Ecole Démo Sukufe ({bucket})"
    school, _director, _accounts, trial_ends_at = create_demo_signup(
        db,
        school_name=school_name,
        school_address=None,
        school_phone=None,
        director_name="Directeur Démo",
        director_email=director_email,
        director_phone=None,
        password=secrets.token_urlsafe(16),
    )
    return school, _demo_account_for_role(db, school.id, role), trial_ends_at
