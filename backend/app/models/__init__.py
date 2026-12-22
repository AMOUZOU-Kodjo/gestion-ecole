"""Modèles SQLAlchemy (importés ici pour Alembic et les tests)."""

from app.models.academic import AcademicYear, Classroom, Level, Term
from app.models.audit_log import AuditLog
from app.models.cash import CashEntry as CashEntry
from app.models.fees import Discount, FeeSchedule, FeeScheduleLine, FeeType, StudentFee
from app.models.followup import PaymentPromise, ReminderLog, ReminderTemplate
from app.models.grades import Attendance as Attendance
from app.models.grades import Grade as Grade
from app.models.grades import Subject as Subject
from app.models.guardian import Guardian, StudentGuardian
from app.models.messages import Message as Message
from app.models.messages import MessageConfig as MessageConfig
from app.models.payments import (
    CancellationRequest,
    CashClosing,
    IdempotencyKey,
    Payment,
    PaymentAllocation,
    Receipt,
    ReceiptCounter,
)
from app.models.refresh_token import RefreshToken
from app.models.school import School
from app.models.student import Enrollment, MatriculeCounter, Student
from app.models.user import User

__all__ = [
    "AcademicYear",
    "AuditLog",
    "CancellationRequest",
    "CashClosing",
    "Classroom",
    "Discount",
    "Enrollment",
    "FeeSchedule",
    "FeeScheduleLine",
    "FeeType",
    "Guardian",
    "IdempotencyKey",
    "Level",
    "MatriculeCounter",
    "Payment",
    "PaymentAllocation",
    "PaymentPromise",
    "Receipt",
    "ReceiptCounter",
    "RefreshToken",
    "ReminderLog",
    "ReminderTemplate",
    "School",
    "Student",
    "StudentFee",
    "StudentGuardian",
    "Term",
    "User",
]
