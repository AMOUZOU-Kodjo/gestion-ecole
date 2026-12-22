"""Notes, matières, bulletins et présences (Lot 3)."""

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.errors import ApiError
from app.core.pagination import Paginated, paginate
from app.core.roles import Role
from app.core.scoping import get_scoped
from app.models.academic import AcademicYear, Classroom, Level, Term
from app.models.grades import Attendance, Grade, Subject
from app.models.student import Student
from app.models.user import User
from app.schemas.grades import (
    AttendanceCreate,
    AttendanceOut,
    GradeOut,
    GradeUpsert,
    ReportCardOut,
    SubjectCreate,
    SubjectOut,
    SubjectUpdate,
)
from app.services.report_cards import build_report_card, render_report_card_pdf

router = APIRouter(tags=["grades"])
DbSession = Annotated[Session, Depends(get_db)]
Writer = Annotated[User, Depends(require_roles(Role.DIRECTOR, Role.SECRETARY, Role.TEACHER))]
Reader = Annotated[
    User, Depends(require_roles(Role.DIRECTOR, Role.SECRETARY, Role.TEACHER, Role.ACCOUNTANT))
]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _subject_out(row: Subject) -> SubjectOut:
    return SubjectOut.model_validate(row)


@router.post("/subjects", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(
    db: DbSession,
    user: Writer,
    _writable: WritableSchool,
    school_id: SchoolId,
    payload: SubjectCreate,
) -> SubjectOut:
    year = get_scoped(db, AcademicYear, payload.academic_year_id, school_id, "YEAR_NOT_FOUND")
    level_id = payload.level_id
    classroom_id = payload.classroom_id
    if level_id is not None:
        get_scoped(db, Level, level_id, school_id, "LEVEL_NOT_FOUND")
    if classroom_id is not None:
        classroom = get_scoped(db, Classroom, classroom_id, school_id, "CLASSROOM_NOT_FOUND")
        if classroom.academic_year_id != year.id:
            raise ApiError(422, "CLASSROOM_YEAR_MISMATCH", "Classe hors année scolaire.")
    subject = Subject(
        school_id=school_id,
        academic_year_id=year.id,
        level_id=level_id,
        classroom_id=classroom_id,
        name=payload.name.strip(),
        coefficient=payload.coefficient,
    )
    db.add(subject)
    db.flush()
    log_audit(
        db,
        action="SUBJECT_CREATED",
        entity="subject",
        entity_id=str(subject.id),
        school_id=school_id,
        user_id=user.id,
        after={"name": subject.name},
    )
    db.commit()
    db.refresh(subject)
    return _subject_out(subject)


@router.get("/subjects", response_model=Paginated[SubjectOut])
def list_subjects(
    db: DbSession,
    _user: Reader,
    school_id: SchoolId,
    academic_year_id: UUID | None = None,
    level_id: UUID | None = None,
    classroom_id: UUID | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 100,
) -> Paginated[SubjectOut]:
    stmt = select(Subject).where(Subject.school_id == school_id)
    if academic_year_id:
        stmt = stmt.where(Subject.academic_year_id == academic_year_id)
    if level_id:
        stmt = stmt.where(Subject.level_id == level_id)
    if classroom_id:
        stmt = stmt.where(Subject.classroom_id == classroom_id)
    result = paginate(db, stmt.order_by(Subject.name, Subject.id), page, page_size)
    return Paginated[SubjectOut](
        items=[_subject_out(x) for x in result.items],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


@router.patch("/subjects/{subject_id}", response_model=SubjectOut)
def update_subject(
    subject_id: UUID,
    payload: SubjectUpdate,
    db: DbSession,
    user: Writer,
    _writable: WritableSchool,
    school_id: SchoolId,
) -> SubjectOut:
    subject = get_scoped(db, Subject, subject_id, school_id, "SUBJECT_NOT_FOUND")
    before = {"name": subject.name, "coefficient": subject.coefficient}
    if payload.name is not None:
        subject.name = payload.name.strip()
    if payload.coefficient is not None:
        subject.coefficient = payload.coefficient
    log_audit(
        db,
        action="SUBJECT_UPDATED",
        entity="subject",
        entity_id=str(subject.id),
        school_id=school_id,
        user_id=user.id,
        before=before,
        after={"name": subject.name, "coefficient": subject.coefficient},
    )
    db.commit()
    db.refresh(subject)
    return _subject_out(subject)


@router.post("/grades", response_model=GradeOut)
def upsert_grade(
    payload: GradeUpsert,
    db: DbSession,
    user: Writer,
    _writable: WritableSchool,
    school_id: SchoolId,
) -> GradeOut:
    term = get_scoped(db, Term, payload.term_id, school_id, "TERM_NOT_FOUND")
    subject = get_scoped(db, Subject, payload.subject_id, school_id, "SUBJECT_NOT_FOUND")
    student = get_scoped(db, Student, payload.student_id, school_id, "STUDENT_NOT_FOUND")
    if subject.academic_year_id != term.academic_year_id:
        raise ApiError(422, "TERM_SUBJECT_MISMATCH", "Matière et période incohérentes.")
    grade = db.scalar(
        select(Grade).where(
            Grade.school_id == school_id,
            Grade.student_id == student.id,
            Grade.subject_id == subject.id,
            Grade.term_id == term.id,
        )
    )
    action = "GRADE_UPDATED" if grade else "GRADE_CREATED"
    if grade is None:
        grade = Grade(
            school_id=school_id,
            academic_year_id=term.academic_year_id,
            term_id=term.id,
            student_id=student.id,
            subject_id=subject.id,
            value=payload.value,
            appreciation=payload.appreciation,
            recorded_by=user.id,
        )
        db.add(grade)
    else:
        grade.value = payload.value
        grade.appreciation = payload.appreciation
        grade.recorded_by = user.id
    db.flush()
    log_audit(
        db,
        action=action,
        entity="grade",
        entity_id=str(grade.id),
        school_id=school_id,
        user_id=user.id,
        after={"value": str(grade.value), "student_id": str(student.id)},
    )
    db.commit()
    db.refresh(grade)
    return GradeOut.model_validate(grade)


@router.get("/grades", response_model=Paginated[GradeOut])
def list_grades(
    db: DbSession,
    _user: Reader,
    school_id: SchoolId,
    student_id: UUID | None = None,
    term_id: UUID | None = None,
    subject_id: UUID | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 200,
) -> Paginated[GradeOut]:
    stmt = select(Grade).where(Grade.school_id == school_id)
    if student_id:
        stmt = stmt.where(Grade.student_id == student_id)
    if term_id:
        stmt = stmt.where(Grade.term_id == term_id)
    if subject_id:
        stmt = stmt.where(Grade.subject_id == subject_id)
    result = paginate(db, stmt.order_by(Grade.created_at.desc(), Grade.id), page, page_size)
    return Paginated[GradeOut](
        items=[GradeOut.model_validate(x) for x in result.items],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


@router.get("/report-cards/{student_id}", response_model=ReportCardOut)
def get_report_card(
    student_id: UUID,
    term_id: UUID,
    db: DbSession,
    _user: Reader,
    school_id: SchoolId,
) -> ReportCardOut:
    return build_report_card(db, school_id=school_id, student_id=student_id, term_id=term_id)


@router.get("/report-cards/{student_id}/pdf")
def get_report_card_pdf(
    student_id: UUID,
    term_id: UUID,
    db: DbSession,
    _user: Reader,
    school_id: SchoolId,
) -> Response:
    card = build_report_card(db, school_id=school_id, student_id=student_id, term_id=term_id)
    content = render_report_card_pdf(card)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="bulletin-{card.matricule}.pdf"'},
    )


@router.post("/attendances", response_model=AttendanceOut)
def upsert_attendance(
    payload: AttendanceCreate,
    db: DbSession,
    user: Writer,
    _writable: WritableSchool,
    school_id: SchoolId,
) -> AttendanceOut:
    year = get_scoped(db, AcademicYear, payload.academic_year_id, school_id, "YEAR_NOT_FOUND")
    classroom = get_scoped(db, Classroom, payload.classroom_id, school_id, "CLASSROOM_NOT_FOUND")
    student = get_scoped(db, Student, payload.student_id, school_id, "STUDENT_NOT_FOUND")
    if classroom.academic_year_id != year.id:
        raise ApiError(422, "CLASSROOM_YEAR_MISMATCH", "Classe hors année scolaire.")
    row = db.scalar(
        select(Attendance).where(
            Attendance.school_id == school_id,
            Attendance.student_id == student.id,
            Attendance.date == payload.date,
        )
    )
    action = "ATTENDANCE_UPDATED" if row else "ATTENDANCE_CREATED"
    if row is None:
        row = Attendance(
            school_id=school_id,
            academic_year_id=year.id,
            classroom_id=classroom.id,
            student_id=student.id,
            date=payload.date,
            status=payload.status,
            note=payload.note,
            recorded_by=user.id,
        )
        db.add(row)
    else:
        row.status = payload.status
        row.note = payload.note
        row.recorded_by = user.id
        row.classroom_id = classroom.id
    db.flush()
    log_audit(
        db,
        action=action,
        entity="attendance",
        entity_id=str(row.id),
        school_id=school_id,
        user_id=user.id,
        after={"status": row.status.value, "student_id": str(student.id), "date": str(row.date)},
    )
    db.commit()
    db.refresh(row)
    return AttendanceOut.model_validate(row)


@router.get("/attendances", response_model=Paginated[AttendanceOut])
def list_attendances(
    db: DbSession,
    _user: Reader,
    school_id: SchoolId,
    student_id: UUID | None = None,
    classroom_id: UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 200,
) -> Paginated[AttendanceOut]:
    stmt = select(Attendance).where(Attendance.school_id == school_id)
    if student_id:
        stmt = stmt.where(Attendance.student_id == student_id)
    if classroom_id:
        stmt = stmt.where(Attendance.classroom_id == classroom_id)
    if date_from:
        stmt = stmt.where(Attendance.date >= date_from)
    if date_to:
        stmt = stmt.where(Attendance.date <= date_to)
    result = paginate(db, stmt.order_by(Attendance.date.desc(), Attendance.id), page, page_size)
    return Paginated[AttendanceOut](
        items=[AttendanceOut.model_validate(x) for x in result.items],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )
