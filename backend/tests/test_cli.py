"""Commandes d'amorçage des premiers comptes."""

from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cli import create_school_director
from app.core.roles import Role
from app.core.security import verify_password
from app.models.user import User
from tests.factories import make_school


def test_cree_le_directeur_dune_ecole(db_session: Session) -> None:
    """Le directeur créé appartient bien à l'école demandée."""
    ecole = make_school(db_session)
    db_session.commit()

    create_school_director(
        "Directeur Test", "directeur@exemple.tg", None, "motdepasse123", ecole.id
    )

    db_session.expire_all()
    directeur = db_session.scalar(select(User).where(User.email == "directeur@exemple.tg"))
    assert directeur is not None
    assert directeur.school_id == ecole.id
    assert directeur.role is Role.DIRECTOR
    assert verify_password("motdepasse123", directeur.password_hash)


def test_refuse_une_ecole_inexistante(db_session: Session) -> None:
    """Aucun compte n'est créé sans école existante."""
    with pytest.raises(SystemExit):
        create_school_director("Directeur", "inconnu@exemple.tg", None, "motdepasse123", uuid4())
