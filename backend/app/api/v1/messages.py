"""Messagerie SMS/WhatsApp (historique + config générique provider+clé) (Lot 4)."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.pagination import Paginated, paginate
from app.core.roles import Role
from app.models.messages import Message, MessageChannel, MessageConfig, MessageStatus
from app.models.user import User
from app.schemas.messages import MessageConfigOut, MessageConfigUpsert, MessageCreate, MessageOut
from app.services.messaging import dispatch_message

router = APIRouter(tags=["messages"])
DbSession = Annotated[Session, Depends(get_db)]
Writer = Annotated[User, Depends(require_roles(Role.DIRECTOR, Role.SECRETARY, Role.ACCOUNTANT))]
Reader = Annotated[User, Depends(require_roles(Role.DIRECTOR, Role.SECRETARY, Role.ACCOUNTANT))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


@router.get("/messages/config", response_model=list[MessageConfigOut])
def list_message_configs(
    db: DbSession,
    _user: Annotated[User, Depends(require_roles(Role.DIRECTOR))],
    school_id: SchoolId,
) -> list[MessageConfigOut]:
    rows = list(
        db.scalars(
            select(MessageConfig)
            .where(MessageConfig.school_id == school_id)
            .order_by(MessageConfig.channel)
        )
    )
    return [MessageConfigOut.model_validate(r) for r in rows]


@router.put("/messages/config", response_model=MessageConfigOut)
def upsert_message_config(
    payload: MessageConfigUpsert,
    db: DbSession,
    user: Annotated[User, Depends(require_roles(Role.DIRECTOR))],
    _writable: WritableSchool,
    school_id: SchoolId,
) -> MessageConfigOut:
    row = db.scalar(
        select(MessageConfig).where(
            MessageConfig.school_id == school_id, MessageConfig.channel == payload.channel
        )
    )
    action = "MESSAGE_CONFIG_UPDATED" if row else "MESSAGE_CONFIG_CREATED"
    if row is None:
        row = MessageConfig(school_id=school_id, **payload.model_dump())
        db.add(row)
    else:
        for k, v in payload.model_dump().items():
            setattr(row, k, v)
    db.flush()
    log_audit(
        db,
        action=action,
        entity="message_config",
        entity_id=str(row.id),
        school_id=school_id,
        user_id=user.id,
        after={"channel": row.channel.value, "provider": row.provider, "is_active": row.is_active},
    )
    db.commit()
    db.refresh(row)
    return MessageConfigOut.model_validate(row)


@router.post("/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def create_message(
    payload: MessageCreate,
    db: DbSession,
    user: Writer,
    _writable: WritableSchool,
    school_id: SchoolId,
) -> MessageOut:
    config = db.scalar(
        select(MessageConfig).where(
            MessageConfig.school_id == school_id,
            MessageConfig.channel == payload.channel,
            MessageConfig.is_active.is_(True),
        )
    )
    msg = Message(
        school_id=school_id,
        student_id=payload.student_id,
        recipient_name=payload.recipient_name,
        recipient_phone=payload.recipient_phone,
        channel=payload.channel,
        body=payload.body,
        status=MessageStatus.PENDING,
        provider=config.provider if config else None,
        created_by=user.id,
    )
    db.add(msg)
    db.flush()
    dispatch_message(db, msg=msg, config=config)
    log_audit(
        db,
        action="MESSAGE_CREATED",
        entity="message",
        entity_id=str(msg.id),
        school_id=school_id,
        user_id=user.id,
        after={"channel": msg.channel.value, "status": msg.status.value},
    )
    db.commit()
    db.refresh(msg)
    return MessageOut.model_validate(msg)


@router.get("/messages", response_model=Paginated[MessageOut])
def list_messages(
    db: DbSession,
    _user: Reader,
    school_id: SchoolId,
    student_id: UUID | None = None,
    channel: MessageChannel | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[MessageOut]:
    stmt = select(Message).where(Message.school_id == school_id)
    if student_id:
        stmt = stmt.where(Message.student_id == student_id)
    if channel:
        stmt = stmt.where(Message.channel == channel)
    result = paginate(db, stmt.order_by(Message.created_at.desc(), Message.id), page, page_size)
    return Paginated[MessageOut](
        items=[MessageOut.model_validate(x) for x in result.items],
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )
