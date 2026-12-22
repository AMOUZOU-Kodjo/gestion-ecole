"""Création/liaison des comptes utilisateur pour élèves et parents."""

import re
import unicodedata
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.roles import Role
from app.core.security import hash_password
from app.models.guardian import Guardian
from app.models.student import Student
from app.models.user import User


def _slug(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^A-Za-z0-9]", "", ascii_text)
    return cleaned.upper() or "ELEVE"


def student_password(student: Student) -> str:
    # Règle confirmée: nom + matricule.
    return f"{_slug(student.last_name)}{student.matricule}"


def ensure_student_account(db: Session, student: Student) -> tuple[User, str | None]:
    """Crée (ou retourne) le compte élève. Retourne le mot de passe si créé."""
    existing = db.scalar(select(User).where(User.student_id == student.id))
    if existing is not None:
        if existing.school_id != student.school_id:
            raise ApiError(409, "ACCOUNT_CONFLICT", "Ce compte élève appartient à une autre école.")
        if not existing.is_active:
            existing.is_active = True
        return existing, None

    username = student.matricule  # identifiant de connexion
    # éviter collision improbable
    conflict = db.scalar(select(User).where(User.phone == username))
    if conflict is not None and conflict.student_id != student.id:
        username = f"{student.matricule}-{str(student.id)[:4]}"

    password = student_password(student)
    user = User(
        school_id=student.school_id,
        student_id=student.id,
        full_name=f"{student.last_name} {student.first_name}".strip(),
        phone=username,
        email=None,
        password_hash=hash_password(password),
        role=Role.STUDENT,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user, password


def ensure_parent_account(
    db: Session, *, school_id: UUID, guardian: Guardian
) -> tuple[User, str | None]:
    """1 parent = 1 compte pour tous ses enfants (clé: téléphone)."""
    existing = db.scalar(
        select(User).where(
            User.school_id == school_id, User.role == Role.PARENT, User.phone == guardian.phone
        )
    )
    if existing is not None:
        if existing.guardian_id is not None and existing.guardian_id != guardian.id:
            raise ApiError(409, "ACCOUNT_CONFLICT", "Ce compte parent est lié à un autre tuteur.")
        existing.guardian_id = guardian.id
        if not existing.is_active:
            existing.is_active = True
        return existing, None
    # compte existant lié au guardian
    by_guardian = db.scalar(select(User).where(User.guardian_id == guardian.id))
    if by_guardian is not None:
        if by_guardian.school_id != school_id:
            raise ApiError(
                409, "ACCOUNT_CONFLICT", "Ce compte parent appartient à une autre école."
            )
        return by_guardian, None

    conflict = db.scalar(select(User).where(User.phone == guardian.phone))
    if conflict is not None:
        raise ApiError(
            409,
            "USER_PHONE_EXISTS",
            "Ce numéro de téléphone est déjà utilisé par un autre compte utilisateur.",
        )
    # mot de passe initial simple basé sur téléphone (affiché une seule fois)
    digits = re.sub(r"\D", "", guardian.phone)
    password = f"Parent{digits[-4:] or '1234'}"
    user = User(
        school_id=school_id,
        guardian_id=guardian.id,
        full_name=guardian.full_name,
        phone=guardian.phone,
        email=guardian.email,
        password_hash=hash_password(password),
        role=Role.PARENT,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user, password
