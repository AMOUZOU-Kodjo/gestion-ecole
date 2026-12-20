"""Pagination uniforme des listes."""

from typing import Generic, TypeVar

from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


class Paginated(BaseModel, Generic[T]):
    """Format de réponse `{items, total, page, page_size}`."""

    items: list[T]
    total: int
    page: int
    page_size: int


def paginate(db: Session, statement: Select[T], page: int, page_size: int) -> Paginated[T]:
    """Appliquer total, décalage et limite sur une requête SQLAlchemy."""
    total = db.scalar(select(func.count()).select_from(statement.subquery())) or 0
    rows = db.scalars(statement.offset((page - 1) * page_size).limit(page_size)).all()
    return Paginated(items=list(rows), total=int(total), page=page, page_size=page_size)
