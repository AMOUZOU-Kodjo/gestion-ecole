"""Impayés, relances, promesses, tableau de bord et exports (M5)."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.followup import DashboardPeriod, ExportFormat, PromiseStatus, ReminderStatus
from app.core.pagination import Paginated
from app.core.roles import Role
from app.models.user import User
from app.schemas.followup import (
    DashboardByClassroomOut,
    DashboardSummaryOut,
    OverdueOut,
    PromiseClose,
    PromiseCreate,
    PromiseOut,
    PromiseUpdate,
    ReminderOut,
    ReminderPrepareIn,
    ReminderTemplateCreate,
    ReminderTemplateOut,
    ReminderTemplateUpdate,
    ReminderUpdate,
    StatementOut,
)
from app.services import exports, followup

router = APIRouter(tags=["followup"])
DbSession = Annotated[Session, Depends(get_db)]
Reader = Annotated[
    User,
    Depends(require_roles(Role.DIRECTOR, Role.ACCOUNTANT, Role.SECRETARY)),
]
Writer = Annotated[User, Depends(require_roles(Role.DIRECTOR, Role.ACCOUNTANT))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]


def _telechargement(contenu: bytes, media_type: str, nom: str) -> Response:
    """Réponse fichier avec nom explicite."""
    return Response(
        content=contenu,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{nom}"'},
    )


@router.get("/overdue", response_model=Paginated[OverdueOut], summary="Lister les impayés échus")
def list_overdue(
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    classroom_id: UUID | None = None,
    level_id: UUID | None = None,
    academic_year_id: UUID | None = None,
    min_days_late: Annotated[int, Query(ge=0)] = 0,
    min_amount: Annotated[int | None, Query(ge=1)] = None,
    max_amount: Annotated[int | None, Query(ge=1)] = None,
    sort: Literal["due_date", "days_late", "balance", "amount", "student_name"] = "days_late",
    order: Literal["asc", "desc"] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=500)] = 50,
) -> Paginated[OverdueOut]:
    """F6.1 : filtres classe, niveau, ancienneté, montant et tri explicite."""
    return followup.overdue(
        db,
        school_id,
        academic_year_id=academic_year_id,
        classroom_id=classroom_id,
        level_id=level_id,
        min_days_late=min_days_late,
        min_amount=min_amount,
        max_amount=max_amount,
        sort=sort,
        order=order,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/reminder-templates", response_model=list[ReminderTemplateOut], summary="Lister les modèles"
)
def list_templates(
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    include_archived: bool = False,
) -> list[ReminderTemplateOut]:
    """F6.3 : modèles personnalisables de l'école."""
    modeles = followup.list_templates(db, school_id, include_archived=include_archived)
    return [ReminderTemplateOut.model_validate(modele) for modele in modeles]


@router.post(
    "/reminder-templates",
    response_model=ReminderTemplateOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un modèle de message",
)
def create_template(
    payload: ReminderTemplateCreate,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> ReminderTemplateOut:
    """Variables autorisées : nom_parent, nom_eleve, montant, echeance, ecole."""
    return ReminderTemplateOut.model_validate(
        followup.create_template(db, school_id, auteur.id, name=payload.name, body=payload.body)
    )


@router.patch(
    "/reminder-templates/{template_id}",
    response_model=ReminderTemplateOut,
    summary="Modifier un modèle de message",
)
def update_template(
    template_id: UUID,
    payload: ReminderTemplateUpdate,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> ReminderTemplateOut:
    """Modification journalisée d'un modèle non archivé."""
    return ReminderTemplateOut.model_validate(
        followup.update_template(
            db,
            school_id,
            auteur.id,
            template_id,
            name=payload.name,
            body=payload.body,
        )
    )


@router.delete(
    "/reminder-templates/{template_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Archiver un modèle de message",
)
def archive_template(
    template_id: UUID,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Response:
    """Aucune suppression physique : le modèle est archivé."""
    followup.archive_template(db, school_id, auteur.id, template_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/reminders/prepare",
    response_model=list[ReminderOut],
    status_code=status.HTTP_201_CREATED,
    summary="Préparer une ou plusieurs relances",
)
def prepare_reminders(
    payload: ReminderPrepareIn,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> list[ReminderOut]:
    """F6.4/F6.5 : textes et liens WhatsApp préremplis, sans envoi automatique."""
    return followup.prepare_reminders(db, school_id, auteur.id, payload)


@router.get("/reminders", response_model=Paginated[ReminderOut], summary="File de suivi")
def list_reminders(
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    student_id: UUID | None = None,
    status: ReminderStatus | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[ReminderOut]:
    """F6.5 : file « à envoyer / envoyé », filtrable par élève."""
    return followup.list_reminders(
        db, school_id, student_id=student_id, status=status, page=page, page_size=page_size
    )


@router.patch(
    "/reminders/{reminder_id}", response_model=ReminderOut, summary="Corriger un brouillon"
)
def update_reminder(
    reminder_id: UUID,
    payload: ReminderUpdate,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> ReminderOut:
    """RG11 : modification permise uniquement tant que le statut est `pending`."""
    return followup.update_reminder(db, school_id, auteur.id, reminder_id, payload)


@router.post(
    "/reminders/{reminder_id}/mark-sent",
    response_model=ReminderOut,
    summary="Confirmer l'envoi manuel d'une relance",
)
def mark_reminder_sent(
    reminder_id: UUID,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> ReminderOut:
    """L'utilisateur confirme avoir envoyé le SMS ou ouvert le lien WhatsApp."""
    return followup.mark_reminder_sent(db, school_id, auteur.id, reminder_id)


@router.get(
    "/payment-promises", response_model=Paginated[PromiseOut], summary="Lister les promesses"
)
def list_promises(
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    student_id: UUID | None = None,
    status: PromiseStatus | None = None,
    due_only: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[PromiseOut]:
    """F6.6 : `due_only=true` affiche les rappels du caissier à la date promise."""
    return followup.list_promises(
        db,
        school_id,
        student_id=student_id,
        status=status,
        due_only=due_only,
        page=page,
        page_size=page_size,
    )


@router.post(
    "/payment-promises",
    response_model=PromiseOut,
    status_code=status.HTTP_201_CREATED,
    summary="Enregistrer une promesse de paiement",
)
def create_promise(
    payload: PromiseCreate,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> PromiseOut:
    """Date et montant obligatoires ; statut initial `pending`."""
    return followup.create_promise(db, school_id, auteur.id, payload)


@router.patch(
    "/payment-promises/{promise_id}", response_model=PromiseOut, summary="Modifier une promesse"
)
def update_promise(
    promise_id: UUID,
    payload: PromiseUpdate,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> PromiseOut:
    """Une promesse clôturée n'est plus modifiable."""
    return followup.update_promise(db, school_id, auteur.id, promise_id, payload)


@router.post(
    "/payment-promises/{promise_id}/close",
    response_model=PromiseOut,
    summary="Clôturer une promesse",
)
def close_promise(
    promise_id: UUID,
    payload: PromiseClose,
    db: DbSession,
    auteur: Writer,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> PromiseOut:
    """Clôture manuelle : `fulfilled` ou `cancelled`, sans rapprochement automatique."""
    return followup.close_promise(db, school_id, auteur.id, promise_id, payload)


@router.get(
    "/students/{student_id}/statement",
    response_model=StatementOut,
    summary="Situation d'un élève (JSON, CSV, XLSX ou PDF)",
)
def student_statement(
    student_id: UUID,
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    format: Literal["json", "csv", "xlsx", "pdf"] = "json",
) -> StatementOut | Response:
    """F6.2/F7.2 : situation complète, avec historique et échéances."""
    etat = followup.statement(db, school_id, student_id)
    if format == "json":
        return etat
    fmt = ExportFormat(format)
    contenu, media_type, nom = exports.render_export(
        headers=exports.STATEMENT_HEADERS,
        rows=exports.statement_rows(etat),
        title=f"Situation - {etat.matricule}",
        filename=f"situation-{etat.matricule}",
        fmt=fmt,
    )
    return _telechargement(contenu, media_type, nom)


@router.get(
    "/dashboard/summary",
    response_model=DashboardSummaryOut,
    summary="Tableau de bord du directeur",
)
def dashboard_summary(
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    period: DashboardPeriod = DashboardPeriod.MONTH,
) -> DashboardSummaryOut:
    """F7.1 : attendu, encaissé, impayé, taux, encaissements et plus gros impayés."""
    return followup.dashboard_summary(db, school_id, period)


@router.get(
    "/dashboard/by-classroom",
    response_model=DashboardByClassroomOut,
    summary="Taux de recouvrement par classe",
)
def dashboard_by_classroom(
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    period: DashboardPeriod = DashboardPeriod.MONTH,
) -> DashboardByClassroomOut:
    """Détail par classe pour l'année courante."""
    return followup.dashboard_by_classroom(db, school_id, period)


@router.get("/exports/payments", summary="Exporter le journal des encaissements")
def export_payments(
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    format: ExportFormat = ExportFormat.CSV,
) -> Response:
    """F7.2 : CSV, XLSX ou PDF ; export journalisé dans l'audit."""
    contenu, media_type, nom = exports.render_export(
        headers=exports.PAYMENT_HEADERS,
        rows=exports.payment_rows(db, school_id),
        title="Journal des encaissements",
        filename="encaissements",
        fmt=format,
    )
    log_audit(
        db,
        action="EXPORT_GENERATED",
        entity="export",
        school_id=school_id,
        user_id=_lecteur.id,
        after={"export": "payments", "format": format.value},
    )
    db.commit()
    return _telechargement(contenu, media_type, nom)


@router.get("/exports/overdue", summary="Exporter l'état des impayés")
def export_overdue(
    db: DbSession,
    _lecteur: Reader,
    school_id: SchoolId,
    format: ExportFormat = ExportFormat.CSV,
    classroom_id: UUID | None = None,
    level_id: UUID | None = None,
    min_days_late: Annotated[int, Query(ge=0)] = 0,
    min_amount: Annotated[int | None, Query(ge=1)] = None,
    max_amount: Annotated[int | None, Query(ge=1)] = None,
) -> Response:
    """F7.2 : mêmes filtres que `/overdue`, dans le format choisi."""
    lignes = exports.overdue_rows(
        db,
        school_id,
        classroom_id=classroom_id,
        level_id=level_id,
        min_days_late=min_days_late,
        min_amount=min_amount,
        max_amount=max_amount,
    )
    contenu, media_type, nom = exports.render_export(
        headers=exports.OVERDUE_HEADERS,
        rows=lignes,
        title="Etat des impayes",
        filename="impayes",
        fmt=format,
    )
    log_audit(
        db,
        action="EXPORT_GENERATED",
        entity="export",
        school_id=school_id,
        user_id=_lecteur.id,
        after={"export": "overdue", "format": format.value, "rows": len(lignes)},
    )
    db.commit()
    return _telechargement(contenu, media_type, nom)
