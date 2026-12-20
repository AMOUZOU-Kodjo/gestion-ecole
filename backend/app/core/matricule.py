"""Attribution concurrente des matricules `AAAA-NNNN` (D012)."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models.student import MatriculeCounter


def _counter_value(db: Session, school_id: UUID, academic_year_id: UUID, *, locked: bool) -> int:
    """Lire le prochain numéro, avec verrouillage si une écriture suit."""
    requete = select(MatriculeCounter).where(
        MatriculeCounter.school_id == school_id,
        MatriculeCounter.academic_year_id == academic_year_id,
    )
    if locked:
        requete = requete.with_for_update()
    counter = db.scalar(requete)
    return counter.next_value if counter is not None else 1


def _sequences(start_year: int, first: int, count: int) -> list[str]:
    if first + count - 1 > 9999:
        raise ApiError(
            409, "MATRICULE_EXHAUSTED", "Plus aucun matricule disponible pour cette année"
        )
    return [f"{start_year:04d}-{sequence:04d}" for sequence in range(first, first + count)]


def preview_matricules(
    db: Session, *, school_id: UUID, academic_year_id: UUID, start_year: int, count: int
) -> list[str]:
    """Simuler une plage de matricules sans toucher au compteur."""
    if count == 0:
        return []
    first = _counter_value(db, school_id, academic_year_id, locked=False)
    return _sequences(start_year, first, count)


def allocate_matricules(
    db: Session, *, school_id: UUID, academic_year_id: UUID, start_year: int, count: int
) -> list[str]:
    """Réserver une plage de numéros, par école et par année scolaire."""
    if count == 0:
        return []
    requete = select(MatriculeCounter).where(
        MatriculeCounter.school_id == school_id,
        MatriculeCounter.academic_year_id == academic_year_id,
    )
    counter = db.scalar(requete.with_for_update())
    if counter is None:
        counter = MatriculeCounter(
            school_id=school_id,
            academic_year_id=academic_year_id,
            next_value=1 + count,
        )
        db.add(counter)
        db.flush()
        first = 1
    else:
        first = counter.next_value
        counter.next_value += count
    return _sequences(start_year, first, count)


def allocate_matricule(
    db: Session, *, school_id: UUID, academic_year_id: UUID, start_year: int
) -> str:
    """Réserver le prochain numéro pour une création unitaire."""
    return allocate_matricules(
        db,
        school_id=school_id,
        academic_year_id=academic_year_id,
        start_year=start_year,
        count=1,
    )[0]
