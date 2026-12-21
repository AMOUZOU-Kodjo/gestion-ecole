"""Inscription démo self-service (30 jours)."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.roles import Role
from app.core.security import hash_password
from app.models.academic import AcademicYear
from app.models.school import School
from app.models.user import User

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
    return school, director, accounts, trial_ends_at


def create_instant_demo(db: Session) -> tuple[School, User, datetime]:
    """Créer un espace démo one-click et renvoyer le directeur à connecter."""
    stamp = secrets.token_hex(3)
    school_name = f"Ecole Démo {stamp.upper()}"
    director_email = f"directeur.{stamp}@demo.sukufe.local"
    director = None
    school, director, _accounts, trial_ends_at = create_demo_signup(
        db,
        school_name=school_name,
        school_address=None,
        school_phone=None,
        director_name="Directeur Démo",
        director_email=director_email,
        director_phone=None,
        password=secrets.token_urlsafe(16),
    )
    return school, director, trial_ends_at
