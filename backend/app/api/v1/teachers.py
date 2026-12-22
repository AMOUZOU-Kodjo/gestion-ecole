"""Espace enseignant: profil, paiements (RH) et emploi du temps (simple)."""

from datetime import UTC, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.errors import ApiError
from app.core.roles import Role
from app.models.academic import AcademicYear, Classroom
from app.models.grades import Subject
from app.models.guardian import Guardian, StudentGuardian
from app.models.student import Enrollment
from app.models.teacher import TeacherPayment, TeacherProfile, TimetableEntry
from app.models.user import User

router = APIRouter(tags=["teachers"])
DbSession = Annotated[Session, Depends(get_db)]
SchoolId = Annotated[UUID, Depends(current_school_id)]
Manager = Annotated[User, Depends(require_roles(Role.DIRECTOR, Role.ACCOUNTANT))]
TeacherUser = Annotated[User, Depends(require_roles(Role.TEACHER))]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _scoped_teacher(db: Session, school_id: UUID, user_id: UUID) -> User:
    target = db.get(User, user_id)
    if target is None or target.school_id != school_id or target.role is not Role.TEACHER:
        raise ApiError(404, "TEACHER_NOT_FOUND", "Enseignant introuvable dans cette école.")
    return target


class TeacherProfileIn(BaseModel):
    education_level: str | None = Field(default=None, max_length=120)
    diplomas: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=2000)


class TeacherPaymentIn(BaseModel):
    user_id: UUID
    amount: Decimal = Field(gt=0)
    kind: str = Field(default="salary", max_length=30)  # salary|transfer|received|other
    method: str | None = Field(default=None, max_length=40)
    reference: str | None = Field(default=None, max_length=120)
    note: str | None = Field(default=None, max_length=500)
    paid_at: datetime | None = None


class TimetableIn(BaseModel):
    academic_year_id: UUID
    classroom_id: UUID
    subject_id: UUID | None = None
    teacher_user_id: UUID | None = None
    weekday: int = Field(ge=0, le=6)
    start_time: str = Field(min_length=4, max_length=5)
    end_time: str = Field(min_length=4, max_length=5)
    room: str | None = Field(default=None, max_length=80)


@router.get("/teachers")
def list_teachers(db: DbSession, _manager: Manager, school_id: SchoolId) -> list[dict]:
    """Lister les enseignants de l'école (directeur/comptable, pour la saisie RH)."""
    users = list(
        db.scalars(
            select(User)
            .where(User.school_id == school_id, User.role == Role.TEACHER)
            .order_by(User.full_name)
        ).all()
    )
    profiles = {
        p.user_id: p
        for p in db.scalars(
            select(TeacherProfile).where(TeacherProfile.school_id == school_id)
        ).all()
    }
    return [
        {
            "id": str(u.id),
            "full_name": u.full_name,
            "email": u.email,
            "phone": u.phone,
            "education_level": profiles[u.id].education_level if u.id in profiles else None,
            "diplomas": profiles[u.id].diplomas if u.id in profiles else None,
        }
        for u in users
    ]


@router.get("/teachers/me")
def teacher_me(db: DbSession, user: TeacherUser, school_id: SchoolId) -> dict:
    profile = db.scalar(
        select(TeacherProfile).where(
            TeacherProfile.school_id == school_id, TeacherProfile.user_id == user.id
        )
    )
    payments = list(
        db.scalars(
            select(TeacherPayment)
            .where(TeacherPayment.school_id == school_id, TeacherPayment.user_id == user.id)
            .order_by(TeacherPayment.paid_at.desc())
            .limit(100)
        ).all()
    )
    timetable = list(
        db.scalars(
            select(TimetableEntry)
            .where(TimetableEntry.school_id == school_id, TimetableEntry.teacher_user_id == user.id)
            .order_by(TimetableEntry.weekday, TimetableEntry.start_time)
        ).all()
    )
    subjects = {
        s.id: s.name
        for s in db.scalars(select(Subject).where(Subject.school_id == school_id)).all()
    }
    classes = {
        c.id: c.name
        for c in db.scalars(select(Classroom).where(Classroom.school_id == school_id)).all()
    }
    return {
        "profile": {
            "education_level": profile.education_level if profile else None,
            "diplomas": profile.diplomas if profile else None,
            "notes": profile.notes if profile else None,
        },
        "payments": [
            {
                "id": str(p.id),
                "amount": str(p.amount),
                "kind": p.kind,
                "method": p.method,
                "reference": p.reference,
                "note": p.note,
                "paid_at": p.paid_at.isoformat(),
            }
            for p in payments
        ],
        "timetable": [
            {
                "id": str(t.id),
                "weekday": t.weekday,
                "start_time": t.start_time,
                "end_time": t.end_time,
                "classroom": classes.get(t.classroom_id),
                "subject": subjects.get(t.subject_id) if t.subject_id else None,
                "room": t.room,
            }
            for t in timetable
        ],
    }


@router.get("/teachers/{user_id}/profile")
def get_teacher_profile(
    user_id: UUID, db: DbSession, _manager: Manager, school_id: SchoolId
) -> dict:
    _scoped_teacher(db, school_id, user_id)
    profile = db.scalar(
        select(TeacherProfile).where(
            TeacherProfile.school_id == school_id, TeacherProfile.user_id == user_id
        )
    )
    payments = list(
        db.scalars(
            select(TeacherPayment)
            .where(TeacherPayment.school_id == school_id, TeacherPayment.user_id == user_id)
            .order_by(TeacherPayment.paid_at.desc())
            .limit(200)
        ).all()
    )
    return {
        "profile": {
            "education_level": profile.education_level if profile else None,
            "diplomas": profile.diplomas if profile else None,
            "notes": profile.notes if profile else None,
        },
        "payments": [
            {
                "id": str(p.id),
                "amount": str(p.amount),
                "kind": p.kind,
                "method": p.method,
                "reference": p.reference,
                "note": p.note,
                "paid_at": p.paid_at.isoformat(),
            }
            for p in payments
        ],
    }


@router.put("/teachers/{user_id}/profile")
def upsert_teacher_profile(
    user_id: UUID,
    payload: TeacherProfileIn,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> dict:
    _scoped_teacher(db, school_id, user_id)
    profile = db.scalar(
        select(TeacherProfile).where(
            TeacherProfile.school_id == school_id, TeacherProfile.user_id == user_id
        )
    )
    if profile is None:
        profile = TeacherProfile(school_id=school_id, user_id=user_id)
        db.add(profile)
    profile.education_level = payload.education_level
    profile.diplomas = payload.diplomas
    profile.notes = payload.notes
    log_audit(
        db,
        action="TEACHER_PROFILE_UPDATED",
        entity="teacher_profile",
        entity_id=str(profile.id),
        user_id=manager.id,
        school_id=school_id,
        ip=request.client.host if request.client else "inconnu",
        after={"user_id": str(user_id), **payload.model_dump()},
    )
    db.commit()
    return {"ok": True}


@router.post("/teachers/payments")
def add_teacher_payment(
    payload: TeacherPaymentIn,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> dict:
    _scoped_teacher(db, school_id, payload.user_id)
    if payload.kind not in {"salary", "transfer", "received", "other"}:
        raise ApiError(422, "PAYMENT_KIND_INVALID", "Type de paiement invalide.")
    row = TeacherPayment(
        school_id=school_id,
        user_id=payload.user_id,
        amount=payload.amount,
        kind=payload.kind,
        method=payload.method,
        reference=payload.reference,
        note=payload.note,
        paid_at=payload.paid_at or datetime.now(UTC),
        created_by_user_id=manager.id,
    )
    db.add(row)
    log_audit(
        db,
        action="TEACHER_PAYMENT_CREATED",
        entity="teacher_payment",
        entity_id=str(row.id),
        user_id=manager.id,
        school_id=school_id,
        ip=request.client.host if request.client else "inconnu",
        after={
            "user_id": str(payload.user_id),
            "amount": str(payload.amount),
            "kind": payload.kind,
        },
    )
    db.commit()
    db.refresh(row)
    return {"id": str(row.id)}


@router.post("/timetable")
def add_timetable(
    payload: TimetableIn,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> dict:
    year = db.get(AcademicYear, payload.academic_year_id)
    classroom = db.get(Classroom, payload.classroom_id)
    if (
        year is None
        or year.school_id != school_id
        or classroom is None
        or classroom.school_id != school_id
    ):
        raise ApiError(404, "NOT_FOUND", "Classe/année introuvable.")
    if payload.classroom_id != classroom.id or classroom.academic_year_id != year.id:
        raise ApiError(422, "CLASSROOM_YEAR_MISMATCH", "La classe n'appartient pas à cette année.")
    if payload.subject_id is not None:
        subject = db.get(Subject, payload.subject_id)
        if subject is None or subject.school_id != school_id:
            raise ApiError(404, "SUBJECT_NOT_FOUND", "Matière introuvable.")
    if payload.teacher_user_id is not None:
        _scoped_teacher(db, school_id, payload.teacher_user_id)
    row = TimetableEntry(
        school_id=school_id,
        academic_year_id=payload.academic_year_id,
        classroom_id=payload.classroom_id,
        subject_id=payload.subject_id,
        teacher_user_id=payload.teacher_user_id,
        weekday=payload.weekday,
        start_time=payload.start_time,
        end_time=payload.end_time,
        room=payload.room,
    )
    db.add(row)
    log_audit(
        db,
        action="TIMETABLE_ENTRY_CREATED",
        entity="timetable_entry",
        entity_id=str(row.id),
        user_id=manager.id,
        school_id=school_id,
        ip=request.client.host if request.client else "inconnu",
        after={"classroom_id": str(payload.classroom_id), "weekday": payload.weekday},
    )
    db.commit()
    db.refresh(row)
    return {"id": str(row.id)}


@router.get("/timetable")
def list_timetable(
    db: DbSession,
    user: Annotated[
        User,
        Depends(
            require_roles(Role.DIRECTOR, Role.SECRETARY, Role.TEACHER, Role.STUDENT, Role.PARENT)
        ),
    ],
    school_id: SchoolId,
    classroom_id: UUID | None = None,
) -> list[dict]:
    stmt = select(TimetableEntry).where(TimetableEntry.school_id == school_id)
    if classroom_id:
        stmt = stmt.where(TimetableEntry.classroom_id == classroom_id)
    if user.role == Role.TEACHER:
        stmt = stmt.where(TimetableEntry.teacher_user_id == user.id)
    elif user.role == Role.STUDENT:
        if user.student_id is None:
            return []
        classroom_ids = db.scalars(
            select(Enrollment.classroom_id).where(
                Enrollment.school_id == school_id, Enrollment.student_id == user.student_id
            )
        ).all()
        if not classroom_ids:
            return []
        stmt = stmt.where(TimetableEntry.classroom_id.in_(list(classroom_ids)))
    elif user.role == Role.PARENT:
        guardians = db.scalars(
            select(Guardian.id).where(
                Guardian.school_id == school_id,
                ((Guardian.email == user.email) | (Guardian.phone == user.phone)),
            )
        ).all()
        guardian_ids = list(guardians)
        if user.guardian_id is not None:
            guardian_ids.append(user.guardian_id)
        if not guardian_ids:
            return []
        student_ids = db.scalars(
            select(StudentGuardian.student_id).where(
                StudentGuardian.school_id == school_id,
                StudentGuardian.guardian_id.in_(list(dict.fromkeys(guardian_ids))),
            )
        ).all()
        if not student_ids:
            return []
        classroom_ids = db.scalars(
            select(Enrollment.classroom_id).where(
                Enrollment.school_id == school_id, Enrollment.student_id.in_(list(student_ids))
            )
        ).all()
        if not classroom_ids:
            return []
        stmt = stmt.where(TimetableEntry.classroom_id.in_(list(classroom_ids)))
    rows = list(db.scalars(stmt.order_by(TimetableEntry.weekday, TimetableEntry.start_time)).all())
    subjects = {
        s.id: s.name
        for s in db.scalars(select(Subject).where(Subject.school_id == school_id)).all()
    }
    classes = {
        c.id: c.name
        for c in db.scalars(select(Classroom).where(Classroom.school_id == school_id)).all()
    }
    users = {
        u.id: u.full_name for u in db.scalars(select(User).where(User.school_id == school_id)).all()
    }
    return [
        {
            "id": str(t.id),
            "weekday": t.weekday,
            "start_time": t.start_time,
            "end_time": t.end_time,
            "classroom_id": str(t.classroom_id),
            "classroom": classes.get(t.classroom_id),
            "subject": subjects.get(t.subject_id) if t.subject_id else None,
            "teacher": users.get(t.teacher_user_id) if t.teacher_user_id else None,
            "room": t.room,
        }
        for t in rows
    ]
