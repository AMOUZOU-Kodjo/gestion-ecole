"""Parents/tuteurs et leur liaison avec les élèves."""

from typing import Annotated, Any, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.errors import ApiError
from app.core.pagination import Paginated, paginate
from app.core.scoping import get_scoped
from app.core.structure import STRUCTURE_MANAGERS
from app.models.guardian import Guardian, StudentGuardian
from app.models.student import Student
from app.models.user import User
from app.schemas.student import (
    AccountCredentialsOut,
    GuardianCreate,
    GuardianOut,
    GuardianUpdate,
    StudentGuardianCreate,
    StudentGuardianOut,
)
from app.services.accounts import ensure_parent_account

router = APIRouter(tags=["guardians"])
DbSession = Annotated[Session, Depends(get_db)]
Manager = Annotated[User, Depends(require_roles(*STRUCTURE_MANAGERS))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _scoped(db: Session, model: type[Any], entity_id: UUID, school_id: UUID, code: str) -> Any:
    """Résolveur local avec un code d'erreur par ressource."""
    return get_scoped(db, model, entity_id, school_id, code)


@router.post(
    "/guardians",
    response_model=GuardianOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un parent",
)
def create_guardian(
    payload: GuardianCreate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Guardian:
    """Créer un parent dans l'école du jeton."""
    guardian = Guardian(school_id=school_id, **payload.model_dump())
    try:
        db.add(guardian)
        db.flush()
        log_audit(
            db,
            action="GUARDIAN_CREATED",
            entity="guardian",
            entity_id=str(guardian.id),
            user_id=manager.id,
            school_id=school_id,
            ip=request.client.host if request.client else "inconnu",
            after={"phone": guardian.phone},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "GUARDIAN_EXISTS", "Un parent utilise déjà ce numéro") from exc
    db.refresh(guardian)
    return guardian


@router.get("/guardians", response_model=Paginated[GuardianOut], summary="Lister les parents")
def list_guardians(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    q: Annotated[str | None, Query(max_length=100)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[GuardianOut]:
    """Lister les parents, avec filtre texte sur nom, téléphone ou e-mail."""
    statement = select(Guardian).where(Guardian.school_id == school_id)
    if q:
        motif = f"%{q.strip()}%"
        statement = statement.where(
            Guardian.full_name.ilike(motif)
            | Guardian.phone.ilike(motif)
            | Guardian.email.ilike(motif)
        )
    resultat = paginate(db, statement.order_by(Guardian.full_name, Guardian.id), page, page_size)
    return cast(Paginated[GuardianOut], resultat)


@router.patch("/guardians/{guardian_id}", response_model=GuardianOut, summary="Modifier un parent")
def update_guardian(
    guardian_id: UUID,
    payload: GuardianUpdate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Guardian:
    """Modifier un parent de l'école."""
    guardian = _scoped(db, Guardian, guardian_id, school_id, "GUARDIAN_NOT_FOUND")
    data = payload.model_dump(exclude_unset=True)
    before = {field: getattr(guardian, field) for field in data}
    for field, value in data.items():
        setattr(guardian, field, value)
    log_audit(
        db,
        action="GUARDIAN_UPDATED",
        entity="guardian",
        entity_id=str(guardian.id),
        user_id=manager.id,
        school_id=school_id,
        ip=request.client.host if request.client else "inconnu",
        before=before,
        after=data,
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "GUARDIAN_EXISTS", "Un parent utilise déjà ce numéro") from exc
    db.refresh(guardian)
    return guardian


@router.post(
    "/students/{student_id}/guardians",
    response_model=StudentGuardianOut,
    status_code=status.HTTP_201_CREATED,
    summary="Lier un parent à un élève",
)
def link_guardian(
    student_id: UUID,
    payload: StudentGuardianCreate,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> StudentGuardianOut:
    """Lier un parent à un élève ; un parent peut servir plusieurs élèves."""
    student = _scoped(db, Student, student_id, school_id, "STUDENT_NOT_FOUND")
    guardian = _scoped(db, Guardian, payload.guardian_id, school_id, "GUARDIAN_NOT_FOUND")
    if payload.is_primary:
        for lien in db.scalars(
            select(StudentGuardian).where(
                StudentGuardian.school_id == school_id,
                StudentGuardian.student_id == student.id,
                StudentGuardian.is_primary.is_(True),
            )
        ).all():
            lien.is_primary = False
    link = StudentGuardian(
        school_id=school_id,
        student_id=student.id,
        guardian_id=guardian.id,
        relationship=payload.relationship,
        is_primary=payload.is_primary,
    )
    try:
        db.add(link)
        db.flush()
        account, password = ensure_parent_account(db, school_id=school_id, guardian=guardian)
        log_audit(
            db,
            action="GUARDIAN_LINKED",
            entity="student_guardian",
            entity_id=str(link.id),
            user_id=manager.id,
            school_id=school_id,
            after={
                "student_id": str(student.id),
                "guardian_id": str(guardian.id),
                "parent_account": True,
            },
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "LINK_EXISTS", "Ce parent est déjà lié à cet élève") from exc
    db.refresh(link)
    return StudentGuardianOut(
        id=link.id,
        school_id=link.school_id,
        student_id=link.student_id,
        guardian_id=link.guardian_id,
        relationship=link.relationship,
        is_primary=link.is_primary,
        account=AccountCredentialsOut(username=account.phone or guardian.phone, password=password)
        if password
        else None,
    )


@router.get(
    "/students/{student_id}/guardians",
    response_model=Paginated[StudentGuardianOut],
    summary="Lister les parents d'un élève",
)
def list_student_guardians(
    student_id: UUID,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[StudentGuardianOut]:
    """Lister les liens parent/élève de l'école."""
    student = _scoped(db, Student, student_id, school_id, "STUDENT_NOT_FOUND")
    statement = select(StudentGuardian).where(
        StudentGuardian.school_id == school_id, StudentGuardian.student_id == student.id
    )
    resultat = paginate(db, statement.order_by(StudentGuardian.is_primary.desc()), page, page_size)
    return cast(Paginated[StudentGuardianOut], resultat)


@router.delete(
    "/students/{student_id}/guardians/{guardian_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Délier un parent d'un élève",
)
def unlink_guardian(
    student_id: UUID,
    guardian_id: UUID,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> None:
    """Supprimer uniquement le lien, jamais le parent ni l'élève."""
    student = _scoped(db, Student, student_id, school_id, "STUDENT_NOT_FOUND")
    link = db.scalar(
        select(StudentGuardian).where(
            StudentGuardian.school_id == school_id,
            StudentGuardian.student_id == student.id,
            StudentGuardian.guardian_id == guardian_id,
        )
    )
    if link is None:
        raise ApiError(404, "LINK_NOT_FOUND", "Lien introuvable")
    log_audit(
        db,
        action="GUARDIAN_UNLINKED",
        entity="student_guardian",
        entity_id=str(link.id),
        user_id=manager.id,
        school_id=school_id,
        ip=request.client.host if request.client else "inconnu",
        before={"guardian_id": str(guardian_id)},
    )
    db.delete(link)
    db.commit()
