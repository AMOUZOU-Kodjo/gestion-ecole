"""Caisse simple : entrées/sorties hors scolarité (Lot 1)."""

from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.finance import CashDirection
from app.core.pagination import Paginated, paginate
from app.core.roles import Role
from app.core.scoping import get_scoped
from app.models.cash import CashEntry
from app.models.payments import Payment
from app.models.user import User
from app.schemas.cash import CashEntryCreate, CashEntryOut, CashSummaryOut
from app.services.exports import render_export

router = APIRouter(tags=["cash"])
DbSession = Annotated[Session, Depends(get_db)]
Casher = Annotated[User, Depends(require_roles(Role.DIRECTOR, Role.ACCOUNTANT))]
Reader = Annotated[User, Depends(require_roles(Role.DIRECTOR, Role.ACCOUNTANT, Role.SECRETARY))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _out(db: Session, entry: CashEntry) -> CashEntryOut:
    user = db.get(User, entry.recorded_by)
    return CashEntryOut(
        id=entry.id,
        school_id=entry.school_id,
        direction=entry.direction,
        amount=entry.amount,
        category=entry.category,
        reason=entry.reason,
        happened_at=entry.happened_at,
        recorded_by=entry.recorded_by,
        recorded_by_name=user.full_name if user else None,
        payment_id=entry.payment_id,
        note=entry.note,
    )


def _totals(db: Session, school_id: UUID) -> tuple[int, int]:
    rows = db.execute(
        select(CashEntry.direction, func.coalesce(func.sum(CashEntry.amount), 0))
        .where(CashEntry.school_id == school_id)
        .group_by(CashEntry.direction)
    ).all()
    total_in = 0
    total_out = 0
    for direction, amount in rows:
        if direction == CashDirection.IN:
            total_in = int(amount)
        else:
            total_out = int(amount)
    return total_in, total_out


@router.post(
    "/cash-entries",
    response_model=CashEntryOut,
    status_code=status.HTTP_201_CREATED,
    summary="Enregistrer un mouvement de caisse",
)
def create_cash_entry(
    db: DbSession,
    cashier: Casher,
    _writable: WritableSchool,
    school_id: SchoolId,
    payload: CashEntryCreate,
) -> CashEntryOut:
    if payload.payment_id is not None:
        get_scoped(db, Payment, payload.payment_id, school_id, "PAYMENT_NOT_FOUND")
    happened_at = payload.happened_at or datetime.now(UTC)
    if happened_at.tzinfo is None:
        happened_at = happened_at.replace(tzinfo=UTC)
    entry = CashEntry(
        school_id=school_id,
        direction=payload.direction,
        amount=payload.amount,
        category=payload.category.strip(),
        reason=payload.reason.strip(),
        happened_at=happened_at,
        recorded_by=cashier.id,
        payment_id=payload.payment_id,
        note=payload.note.strip() if payload.note else None,
    )
    db.add(entry)
    db.flush()
    log_audit(
        db,
        action="CASH_ENTRY_CREATED",
        entity="cash_entry",
        entity_id=str(entry.id),
        school_id=school_id,
        user_id=cashier.id,
        after={
            "direction": entry.direction.value,
            "amount": entry.amount,
            "category": entry.category,
        },
    )
    db.commit()
    db.refresh(entry)
    return _out(db, entry)


@router.get(
    "/cash-entries",
    response_model=Paginated[CashEntryOut],
    summary="Lister les mouvements de caisse",
)
def list_cash_entries(
    db: DbSession,
    _reader: Reader,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[CashEntryOut]:
    result = paginate(
        db,
        select(CashEntry)
        .where(CashEntry.school_id == school_id)
        .order_by(CashEntry.happened_at.desc(), CashEntry.id.desc()),
        page,
        page_size,
    )
    return Paginated[CashEntryOut](
        items=[_out(db, entry) for entry in result.items],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


@router.get("/cash-entries/summary", response_model=CashSummaryOut, summary="Résumé de caisse")
def cash_summary(db: DbSession, _reader: Reader, school_id: SchoolId) -> CashSummaryOut:
    total_in, total_out = _totals(db, school_id)
    return CashSummaryOut(total_in=total_in, total_out=total_out, balance=total_in - total_out)


@router.get("/cash-entries/export", summary="Exporter les mouvements de caisse")
def export_cash_entries(
    db: DbSession,
    _reader: Reader,
    school_id: SchoolId,
    format: str = Query("csv", pattern="^(csv|xlsx|pdf)$"),
) -> Response:
    rows = list(
        db.scalars(
            select(CashEntry)
            .where(CashEntry.school_id == school_id)
            .order_by(CashEntry.happened_at.desc())
        ).all()
    )
    headers = [
        "Date",
        "Sens",
        "Catégorie",
        "Motif",
        "Montant",
        "Utilisateur",
        "Lien encaissement",
        "Note",
    ]
    data = []
    for entry in rows:
        user = db.get(User, entry.recorded_by)
        data.append(
            [
                entry.happened_at.date().isoformat(),
                "Entrée" if entry.direction == CashDirection.IN else "Sortie",
                entry.category,
                entry.reason,
                entry.amount,
                user.full_name if user else "",
                str(entry.payment_id) if entry.payment_id else "",
                entry.note or "",
            ]
        )
    from app.core.followup import ExportFormat

    fmt = {"csv": ExportFormat.CSV, "xlsx": ExportFormat.XLSX, "pdf": ExportFormat.PDF}[format]
    content, media_type, filename = render_export(
        headers=headers,
        rows=data,
        title="Mouvements de caisse",
        filename="caisse-mouvements",
        fmt=fmt,
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
