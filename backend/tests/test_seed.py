"""Le jeu de démonstration est explicite et idempotent."""

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.cli import seed_demo_data
from app.core.config import settings
from app.core.roles import Role
from app.core.security import verify_password
from app.models.fees import StudentFee
from app.models.guardian import Guardian
from app.models.payments import Payment, Receipt
from app.models.school import School
from app.models.student import Student
from app.models.user import User
from app.seeding import MOT_DE_PASSE_DEMO, NOM_ECOLE, seed_demo


def compte(db: Session, modele: object) -> int:
    """Compter les lignes d'un modèle après les commits du seed."""
    return int(db.scalar(select(func.count()).select_from(modele)) or 0)


def test_seed_cree_un_jeu_complet_et_ne_le_duplique_pas(db_session: Session) -> None:
    assert seed_demo(db_session) is True

    assert compte(db_session, School) == 1
    assert compte(db_session, Student) == 3
    assert compte(db_session, StudentFee) == 9
    assert compte(db_session, Guardian) == 1
    assert compte(db_session, Payment) == 1
    assert compte(db_session, Receipt) == 1

    roles = set(db_session.scalars(select(User.role)).all())
    assert roles == {Role.DIRECTOR, Role.ACCOUNTANT, Role.SECRETARY, Role.TEACHER, Role.PARENT}

    directeur = db_session.scalar(select(User).where(User.role == Role.DIRECTOR))
    assert directeur is not None
    assert directeur.email == "demo-directeur@exemple.tg"
    assert verify_password(MOT_DE_PASSE_DEMO, directeur.password_hash)

    ecole = db_session.scalar(select(School).where(School.name == NOM_ECOLE))
    assert ecole is not None

    assert seed_demo(db_session) is False
    assert compte(db_session, School) == 1
    assert compte(db_session, Student) == 3
    assert compte(db_session, Payment) == 1


def test_refus_de_seed_en_production_sans_force(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "app_env", "production")

    with pytest.raises(SystemExit, match="production"):
        seed_demo_data()
