"""Modèles SQLAlchemy (importés ici pour Alembic et les tests)."""

from app.models.academic import AcademicYear, Classroom, Level, Term
from app.models.audit_log import AuditLog
from app.models.guardian import Guardian, StudentGuardian
from app.models.refresh_token import RefreshToken
from app.models.school import School
from app.models.student import Enrollment, MatriculeCounter, Student
from app.models.user import User

__all__ = [
    "AcademicYear",
    "AuditLog",
    "Classroom",
    "Enrollment",
    "Guardian",
    "Level",
    "MatriculeCounter",
    "RefreshToken",
    "School",
    "Student",
    "StudentGuardian",
    "Term",
    "User",
]
