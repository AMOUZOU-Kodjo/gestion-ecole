"""Conformité des enums ORM avec les types créés par les migrations."""

from app.core.roles import Role
from app.core.structure import EnrollmentStatus, StudentStatus
from app.models.student import Enrollment, Student
from app.models.user import User


def test_role_ecrit_les_valeurs_de_la_migration() -> None:
    """La colonne `user_role` stocke `super_admin`, pas `SUPER_ADMIN`."""
    assert User.__table__.c.role.type.enums == [role.value for role in Role]


def test_statuts_ecrivent_les_valeurs_de_la_migration() -> None:
    """Les statuts élève et inscription suivent les valeurs des migrations."""
    assert Student.__table__.c.status.type.enums == [statut.value for statut in StudentStatus]
    assert Enrollment.__table__.c.status.type.enums == [statut.value for statut in EnrollmentStatus]
