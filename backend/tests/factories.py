"""Fabriques de données pour les tests."""

import uuid

from sqlalchemy.orm import Session

from app.core.roles import Role
from app.core.security import hash_password
from app.models.school import School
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
