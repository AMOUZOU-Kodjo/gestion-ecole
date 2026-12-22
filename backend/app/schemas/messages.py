"""Schémas messagerie (Lot 4)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.messages import MessageChannel, MessageStatus
from app.schemas.auth import StrictModel


class MessageCreate(StrictModel):
    student_id: UUID | None = None
    recipient_name: str | None = Field(default=None, max_length=200)
    recipient_phone: str = Field(min_length=4, max_length=30)
    channel: MessageChannel
    body: str = Field(min_length=1, max_length=2000)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    student_id: UUID | None
    recipient_name: str | None
    recipient_phone: str
    channel: MessageChannel
    body: str
    status: MessageStatus
    provider: str | None
    error: str | None
    created_by: UUID
    sent_at: datetime | None
    created_at: datetime


class MessageConfigUpsert(StrictModel):
    channel: MessageChannel
    provider: str = Field(min_length=1, max_length=80)
    api_url: str | None = Field(default=None, max_length=500)
    api_key: str | None = Field(default=None, max_length=500)
    sender: str | None = Field(default=None, max_length=120)
    is_active: bool = True


class MessageConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    channel: MessageChannel
    provider: str
    api_url: str | None
    api_key: str | None
    sender: str | None
    is_active: bool
