"""Impayés, relances, promesses et tableau de bord (jalon M5)."""

import calendar
import string
import uuid
from datetime import UTC, date, datetime, timedelta
from urllib.parse import quote

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.errors import ApiError
from app.core.finance import PaymentStatus
from app.core.followup import DashboardPeriod, PromiseStatus, ReminderStatus
from app.core.pagination import Paginated
from app.core.structure import StudentFeeStatus
from app.models.academic import AcademicYear, Classroom, Level
from app.models.fees import StudentFee
from app.models.followup import PaymentPromise, ReminderLog, ReminderTemplate
from app.models.guardian import Guardian, StudentGuardian
from app.models.mixins import utcnow
from app.models.payments import Payment, Receipt
from app.models.school import School
from app.models.student import Enrollment, Student
from app.schemas.followup import (
    DashboardByClassroomOut,
    DashboardSummaryOut,
    OverdueOut,
    PromiseClose,
    PromiseCreate,
    PromiseOut,
    PromiseUpdate,
    RankedOverdueOut,
    RateRowOut,
    ReminderOut,
    ReminderPrepareIn,
    ReminderUpdate,
    StatementFeeOut,
    StatementOut,
    StatementPaymentOut,
    StatementPromiseOut,
    StatementReminderOut,
    validate_body,
)

MESSAGE_PAR_DEFAUT = (
    "Bonjour {nom_parent}, le solde de {nom_eleve} est de {montant} FCFA "
    "(echeance du {echeance}). Merci de votre retour. - {ecole}"
)


def _student(db: Session, school_id: uuid.UUID, student_id: uuid.UUID) -> Student:
    student = db.get(Student, student_id)
    if student is None or student.school_id != school_id:
        raise ApiError(404, "STUDENT_NOT_FOUND", "Élève introuvable")
    return student


def normalize_phone(raw: str) -> str:
    """Normaliser un numéro togolais en 11 chiffres avec indicatif 228."""
    digits = "".join(caractere for caractere in raw if caractere.isdigit())
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) == 8:
        return f"228{digits}"
    if len(digits) == 11 and digits.startswith("228"):
        return digits
    raise ApiError(
        422,
        "INVALID_PHONE",
        "Numéro togolais invalide : 8 chiffres ou indicatif 228 attendu",
    )


def render_message(
    body: str,
    *,
    nom_parent: str,
    nom_eleve: str,
    montant: int,
    echeance: date | None,
    ecole: str,
) -> str:
    """Remplacer les cinq variables autorisées dans un modèle de message."""
    valeurs = {
        "nom_parent": nom_parent,
        "nom_eleve": nom_eleve,
        "montant": str(montant),
        "echeance": echeance.strftime("%d/%m/%Y") if echeance is not None else "-",
        "ecole": ecole,
    }
    try:
        return string.Formatter().vformat(body, (), valeurs)
    except (KeyError, IndexError, ValueError) as exc:
        raise ApiError(422, "INVALID_TEMPLATE", "Variables de message invalides") from exc


def whatsapp_url(phone: str | None, message: str) -> str | None:
    """Lien wa.me prérempli ; absent si aucun parent n'est renseigné."""
    if phone is None:
        return None
    return f"https://wa.me/{phone}?text={quote(message)}"


def normalize_phone_or_none(raw: str | None) -> str | None:
    """Un numéro invalide n'empêche pas la préparation de la relance."""
    if raw is None:
        return None
    try:
        return normalize_phone(raw)
    except ApiError:
        return None


def primary_guardian(db: Session, school_id: uuid.UUID, student_id: uuid.UUID) -> Guardian | None:
    """Parent principal d'un élève, ou premier parent lié."""
    return db.scalar(
        select(Guardian)
        .join(StudentGuardian, StudentGuardian.guardian_id == Guardian.id)
        .where(
            Guardian.school_id == school_id,
            StudentGuardian.school_id == school_id,
            StudentGuardian.student_id == student_id,
        )
        .order_by(StudentGuardian.is_primary.desc(), Guardian.created_at, Guardian.id)
    )


def fees_for_student(db: Session, school_id: uuid.UUID, student_id: uuid.UUID) -> list[StudentFee]:
    """Échéances d'un élève, de la plus ancienne à la plus récente."""
    return list(
        db.scalars(
            select(StudentFee)
            .join(Enrollment, Enrollment.id == StudentFee.enrollment_id)
            .where(
                StudentFee.school_id == school_id,
                Enrollment.student_id == student_id,
            )
            .order_by(StudentFee.due_date, StudentFee.created_at, StudentFee.id)
        ).all()
    )


def balance_of(fee: StudentFee) -> int:
    """Solde d'une échéance ; une avance reste sur le paiement (D022)."""
    if fee.status is StudentFeeStatus.CANCELLED:
        return 0
    return max(0, fee.amount_due - fee.discount_amount - fee.amount_paid)


def student_totals(
    db: Session, school_id: uuid.UUID, student_id: uuid.UUID
) -> tuple[int, int, int, int, list[StudentFee]]:
    """Total dû, total payé, solde, impayé échu et échéances d'un élève."""
    fees = fees_for_student(db, school_id, student_id)
    actives = [fee for fee in fees if fee.status is not StudentFeeStatus.CANCELLED]
    total_due = sum(fee.amount_due - fee.discount_amount for fee in actives)
    total_paid = sum(fee.amount_paid for fee in actives)
    today = datetime.now(UTC).date()
    overdue = sum(balance_of(fee) for fee in actives if fee.due_date < today)
    return total_due, total_paid, total_due - total_paid, overdue, fees


def statement(db: Session, school_id: uuid.UUID, student_id: uuid.UUID) -> StatementOut:
    """Situation complète d'un élève : soldes, échéances, paiements, relances."""
    student = _student(db, school_id, student_id)
    total_due, total_paid, solde, impaye_echeances, fees = student_totals(db, school_id, student_id)
    payments = list(
        db.scalars(
            select(Payment)
            .where(Payment.school_id == school_id, Payment.student_id == student_id)
            .order_by(Payment.paid_at.desc(), Payment.id)
        ).all()
    )
    recus = {
        receipt.payment_id: receipt.number
        for receipt in db.scalars(
            select(Receipt).where(
                Receipt.school_id == school_id,
                Receipt.payment_id.in_([payment.id for payment in payments]),
            )
        ).all()
    }
    reminders = list(
        db.scalars(
            select(ReminderLog)
            .where(ReminderLog.school_id == school_id, ReminderLog.student_id == student_id)
            .order_by(ReminderLog.created_at.desc(), ReminderLog.id)
        ).all()
    )
    promises = list(
        db.scalars(
            select(PaymentPromise)
            .where(PaymentPromise.school_id == school_id, PaymentPromise.student_id == student_id)
            .order_by(PaymentPromise.promised_date, PaymentPromise.id)
        ).all()
    )
    inscription = db.scalar(
        select(Enrollment)
        .where(Enrollment.school_id == school_id, Enrollment.student_id == student_id)
        .order_by(Enrollment.created_at.desc(), Enrollment.id)
    )
    classe = db.get(Classroom, inscription.classroom_id) if inscription is not None else None
    annee = db.get(AcademicYear, inscription.academic_year_id) if inscription is not None else None
    return StatementOut(
        school_id=school_id,
        student_id=student.id,
        matricule=student.matricule,
        student_name=f"{student.last_name} {student.first_name}",
        classroom_name=classe.name if classe is not None else None,
        academic_year_label=annee.label if annee is not None else None,
        total_due=total_due,
        total_paid=total_paid,
        balance=solde,
        overdue_amount=impaye_echeances,
        fees=[
            StatementFeeOut(
                id=fee.id,
                label=fee.label,
                due_date=fee.due_date,
                amount_due=fee.amount_due,
                discount_amount=fee.discount_amount,
                amount_paid=fee.amount_paid,
                balance=balance_of(fee),
                status=fee.status,
            )
            for fee in fees
        ],
        payments=[
            StatementPaymentOut(
                id=payment.id,
                receipt_number=recus.get(payment.id, ""),
                amount=payment.amount,
                method=payment.method,
                paid_at=payment.paid_at,
                payer_name=payment.payer_name,
                status=payment.status,
            )
            for payment in payments
        ],
        reminders=[
            StatementReminderOut(
                id=reminder.id,
                channel=reminder.channel,
                status=reminder.status,
                body=reminder.body,
                created_at=reminder.created_at,
                sent_at=reminder.sent_at,
            )
            for reminder in reminders
        ],
        promises=[
            StatementPromiseOut(
                id=promise.id,
                promised_date=promise.promised_date,
                amount=promise.amount,
                status=promise.status,
                note=promise.note,
            )
            for promise in promises
        ],
    )


SOLDE_EXPR = StudentFee.amount_due - StudentFee.discount_amount - StudentFee.amount_paid


def _overdue_statement(
    *,
    academic_year_id: uuid.UUID | None,
    classroom_id: uuid.UUID | None,
    level_id: uuid.UUID | None,
    min_days_late: int,
    min_amount: int | None,
    max_amount: int | None,
) -> Select[StudentFee, Student, Enrollment, Classroom, Level]:
    """Requête des échéances en retard (RG4) avec leurs libellés."""
    today = datetime.now(UTC).date()
    statement = (
        select(StudentFee, Student, Enrollment, Classroom, Level)
        .join(Enrollment, Enrollment.id == StudentFee.enrollment_id)
        .join(Student, Student.id == Enrollment.student_id)
        .join(Classroom, Classroom.id == Enrollment.classroom_id)
        .join(Level, Level.id == Classroom.level_id)
        .where(
            StudentFee.status != StudentFeeStatus.CANCELLED,
            SOLDE_EXPR > 0,
            StudentFee.due_date < today,
            StudentFee.due_date <= today - timedelta(days=min_days_late),
        )
    )
    if academic_year_id is not None:
        statement = statement.where(Enrollment.academic_year_id == academic_year_id)
    if classroom_id is not None:
        statement = statement.where(Enrollment.classroom_id == classroom_id)
    if level_id is not None:
        statement = statement.where(Classroom.level_id == level_id)
    if min_amount is not None:
        statement = statement.where(min_amount <= SOLDE_EXPR)
    if max_amount is not None:
        statement = statement.where(max_amount >= SOLDE_EXPR)
    return statement


TRI_IMPAYES = {
    "due_date": StudentFee.due_date,
    "days_late": StudentFee.due_date,
    "balance": SOLDE_EXPR,
    "amount": SOLDE_EXPR,
    "student_name": Student.last_name,
}


def overdue(
    db: Session,
    school_id: uuid.UUID,
    *,
    academic_year_id: uuid.UUID | None = None,
    classroom_id: uuid.UUID | None = None,
    level_id: uuid.UUID | None = None,
    min_days_late: int = 0,
    min_amount: int | None = None,
    max_amount: int | None = None,
    sort: str = "days_late",
    order: str = "desc",
    page: int = 1,
    page_size: int = 50,
) -> Paginated[OverdueOut]:
    """Liste filtrable et triable des impayés échus."""
    requete = _overdue_statement(
        academic_year_id=academic_year_id,
        classroom_id=classroom_id,
        level_id=level_id,
        min_days_late=min_days_late,
        min_amount=min_amount,
        max_amount=max_amount,
    ).where(StudentFee.school_id == school_id)
    total = db.scalar(select(func.count()).select_from(requete.subquery())) or 0
    colonne = TRI_IMPAYES.get(sort, StudentFee.due_date)
    ascendant = order == "asc"
    if sort == "days_late":
        ascendant = not ascendant
    direction = colonne.asc() if ascendant else colonne.desc()
    lignes = db.execute(
        requete.order_by(direction, StudentFee.id).offset((page - 1) * page_size).limit(page_size)
    ).all()
    today = datetime.now(UTC).date()
    items = [
        OverdueOut(
            student_id=student.id,
            matricule=student.matricule,
            student_name=f"{student.last_name} {student.first_name}",
            enrollment_id=enrollment.id,
            classroom_id=classroom.id,
            classroom_name=classroom.name,
            level_id=level.id,
            level_name=level.name,
            fee_id=fee.id,
            fee_label=fee.label,
            due_date=fee.due_date,
            amount_due=fee.amount_due,
            amount_paid=fee.amount_paid,
            balance=balance_of(fee),
            days_late=(today - fee.due_date).days,
        )
        for fee, student, enrollment, classroom, level in lignes
    ]
    return Paginated(items=items, total=int(total), page=page, page_size=page_size)


def _reminder_out(db: Session, reminder: ReminderLog) -> ReminderOut:
    student = db.get(Student, reminder.student_id)
    assert student is not None
    phone = reminder.guardian_phone
    return ReminderOut(
        id=reminder.id,
        school_id=reminder.school_id,
        student_id=reminder.student_id,
        student_name=f"{student.last_name} {student.first_name}",
        guardian_id=reminder.guardian_id,
        guardian_phone=phone,
        channel=reminder.channel,
        body=reminder.body,
        whatsapp_url=whatsapp_url(phone, reminder.body),
        status=reminder.status,
        created_at=reminder.created_at,
        sent_at=reminder.sent_at,
        sent_by=reminder.sent_by,
    )


def list_templates(
    db: Session, school_id: uuid.UUID, *, include_archived: bool = False
) -> list[ReminderTemplate]:
    """Modèles de l'école, actifs par défaut."""
    requete = select(ReminderTemplate).where(ReminderTemplate.school_id == school_id)
    if not include_archived:
        requete = requete.where(ReminderTemplate.archived_at.is_(None))
    return list(db.scalars(requete.order_by(ReminderTemplate.name, ReminderTemplate.id)).all())


def _scoped_template(db: Session, school_id: uuid.UUID, template_id: uuid.UUID) -> ReminderTemplate:
    modele = db.get(ReminderTemplate, template_id)
    if modele is None or modele.school_id != school_id:
        raise ApiError(404, "TEMPLATE_NOT_FOUND", "Modèle de message introuvable")
    return modele


def create_template(
    db: Session, school_id: uuid.UUID, user_id: uuid.UUID, *, name: str, body: str
) -> ReminderTemplate:
    """Créer un modèle de message avec les cinq variables autorisées."""
    modele = ReminderTemplate(school_id=school_id, name=name, body=validate_body(body))
    db.add(modele)
    db.flush()
    log_audit(
        db,
        action="REMINDER_TEMPLATE_CREATED",
        entity="reminder_template",
        entity_id=str(modele.id),
        school_id=school_id,
        user_id=user_id,
        after={"name": name, "body": modele.body},
    )
    db.commit()
    return modele


def update_template(
    db: Session,
    school_id: uuid.UUID,
    user_id: uuid.UUID,
    template_id: uuid.UUID,
    *,
    name: str | None,
    body: str | None,
) -> ReminderTemplate:
    """Modifier un modèle non archivé."""
    modele = _scoped_template(db, school_id, template_id)
    if modele.archived_at is not None:
        raise ApiError(409, "TEMPLATE_ARCHIVED", "Ce modèle est archivé")
    avant = {"name": modele.name, "body": modele.body}
    if name is not None:
        modele.name = name
    if body is not None:
        modele.body = validate_body(body)
    db.flush()
    log_audit(
        db,
        action="REMINDER_TEMPLATE_UPDATED",
        entity="reminder_template",
        entity_id=str(modele.id),
        school_id=school_id,
        user_id=user_id,
        before=avant,
        after={"name": modele.name, "body": modele.body},
    )
    db.commit()
    return modele


def archive_template(
    db: Session, school_id: uuid.UUID, user_id: uuid.UUID, template_id: uuid.UUID
) -> None:
    """Archivage logique d'un modèle ; les relances déjà préparées conservent leur texte."""
    modele = _scoped_template(db, school_id, template_id)
    if modele.archived_at is None:
        modele.archived_at = utcnow()
        db.flush()
        log_audit(
            db,
            action="REMINDER_TEMPLATE_ARCHIVED",
            entity="reminder_template",
            entity_id=str(modele.id),
            school_id=school_id,
            user_id=user_id,
            after={"archived_at": str(modele.archived_at)},
        )
        db.commit()


def _render_for_student(
    db: Session,
    school_id: uuid.UUID,
    student: Student,
    gabarit: str,
    montant: int,
    echeance: date | None,
) -> str:
    """Rendre un message avec le parent et l'école de l'élève."""
    guardian = primary_guardian(db, school_id, student.id)
    ecole = db.get(School, school_id)
    assert ecole is not None
    return render_message(
        gabarit,
        nom_parent=guardian.full_name if guardian is not None else "Parent",
        nom_eleve=f"{student.last_name} {student.first_name}",
        montant=montant,
        echeance=echeance,
        ecole=ecole.name,
    )


def prepare_reminders(
    db: Session, school_id: uuid.UUID, user_id: uuid.UUID, payload: ReminderPrepareIn
) -> list[ReminderOut]:
    """Préparer une ou plusieurs relances ; aucun envoi automatique (F6.4)."""
    modele = None
    if payload.template_id is not None:
        modele = db.get(ReminderTemplate, payload.template_id)
        if modele is None or modele.school_id != school_id or modele.archived_at is not None:
            raise ApiError(404, "TEMPLATE_NOT_FOUND", "Modèle de message introuvable")
    gabarit = validate_body(payload.body or (modele.body if modele else MESSAGE_PAR_DEFAUT))

    cibles: list[tuple[Student, int, date | None]] = []
    if payload.student_ids:
        for student_id in dict.fromkeys(payload.student_ids):
            student = _student(db, school_id, student_id)
            _total_du, _total_paye, solde, _impaye, fees = student_totals(db, school_id, student_id)
            echeance = min((fee.due_date for fee in fees if balance_of(fee) > 0), default=None)
            cibles.append((student, max(0, solde), echeance))
    else:
        liste = overdue(
            db,
            school_id,
            academic_year_id=payload.academic_year_id,
            classroom_id=payload.classroom_id,
            level_id=payload.level_id,
            min_days_late=payload.min_days_late,
            min_amount=payload.min_amount,
            max_amount=payload.max_amount,
            page=1,
            page_size=payload.limit,
        )
        par_eleve: dict[uuid.UUID, tuple[Student, int, date | None]] = {}
        for ligne in liste.items:
            student = _student(db, school_id, ligne.student_id)
            precedent = par_eleve.get(student.id)
            if precedent is None or ligne.balance > precedent[1]:
                par_eleve[student.id] = (student, ligne.balance, ligne.due_date)
        cibles = list(par_eleve.values())

    crees: list[ReminderLog] = []
    for student, montant, echeance in cibles:
        guardian = primary_guardian(db, school_id, student.id)
        phone = normalize_phone_or_none(guardian.phone) if guardian is not None else None
        corps = _render_for_student(db, school_id, student, gabarit, montant, echeance)
        relance = ReminderLog(
            school_id=school_id,
            student_id=student.id,
            guardian_id=guardian.id if guardian is not None else None,
            guardian_phone=phone,
            channel=payload.channel,
            body=corps,
            status=ReminderStatus.PENDING,
            sent_by=user_id,
        )
        db.add(relance)
        crees.append(relance)
    if crees:
        db.flush()
        log_audit(
            db,
            action="REMINDERS_PREPARED",
            entity="reminder_log",
            school_id=school_id,
            user_id=user_id,
            after={"count": len(crees), "student_ids": [str(r.student_id) for r in crees]},
        )
        db.commit()
    return [_reminder_out(db, relance) for relance in crees]


def list_reminders(
    db: Session,
    school_id: uuid.UUID,
    *,
    student_id: uuid.UUID | None = None,
    status: ReminderStatus | None = None,
    page: int = 1,
    page_size: int = 50,
) -> Paginated[ReminderOut]:
    """File de suivi des relances, avec filtres élève et statut."""
    requete = select(ReminderLog).where(ReminderLog.school_id == school_id)
    if student_id is not None:
        requete = requete.where(ReminderLog.student_id == student_id)
    if status is not None:
        requete = requete.where(ReminderLog.status == status)
    total = db.scalar(select(func.count()).select_from(requete.subquery())) or 0
    relances = list(
        db.scalars(
            requete.order_by(ReminderLog.created_at.desc(), ReminderLog.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return Paginated(
        items=[_reminder_out(db, relance) for relance in relances],
        total=int(total),
        page=page,
        page_size=page_size,
    )


def _scoped_reminder(db: Session, school_id: uuid.UUID, reminder_id: uuid.UUID) -> ReminderLog:
    reminder = db.get(ReminderLog, reminder_id)
    if reminder is None or reminder.school_id != school_id:
        raise ApiError(404, "REMINDER_NOT_FOUND", "Relance introuvable")
    return reminder


def update_reminder(
    db: Session,
    school_id: uuid.UUID,
    user_id: uuid.UUID,
    reminder_id: uuid.UUID,
    payload: ReminderUpdate,
) -> ReminderOut:
    """RG11 : un brouillon reste modifiable avant marquage « envoyé »."""
    reminder = _scoped_reminder(db, school_id, reminder_id)
    if reminder.status is not ReminderStatus.PENDING:
        raise ApiError(409, "REMINDER_ALREADY_SENT", "Une relance envoyée n'est plus modifiable")
    avant = {"body": reminder.body, "channel": reminder.channel.value}
    if payload.body is not None:
        student = _student(db, school_id, reminder.student_id)
        _total_du, _total_paye, solde, _impaye, fees = student_totals(db, school_id, student.id)
        echeance = min((fee.due_date for fee in fees if balance_of(fee) > 0), default=None)
        reminder.body = _render_for_student(
            db, school_id, student, payload.body, max(0, solde), echeance
        )
    if payload.channel is not None:
        reminder.channel = payload.channel
    db.flush()
    log_audit(
        db,
        action="REMINDER_UPDATED",
        entity="reminder_log",
        entity_id=str(reminder.id),
        school_id=school_id,
        user_id=user_id,
        before=avant,
        after={"body": reminder.body, "channel": reminder.channel.value},
    )
    db.commit()
    return _reminder_out(db, reminder)


def mark_reminder_sent(
    db: Session, school_id: uuid.UUID, user_id: uuid.UUID, reminder_id: uuid.UUID
) -> ReminderOut:
    """Confirmer l'envoi manuel ; aucun message n'est envoyé par l'API."""
    reminder = _scoped_reminder(db, school_id, reminder_id)
    if reminder.status is ReminderStatus.SENT:
        raise ApiError(409, "REMINDER_ALREADY_SENT", "Cette relance est déjà marquée envoyée")
    reminder.status = ReminderStatus.SENT
    reminder.sent_at = utcnow()
    db.flush()
    log_audit(
        db,
        action="REMINDER_MARKED_SENT",
        entity="reminder_log",
        entity_id=str(reminder.id),
        school_id=school_id,
        user_id=user_id,
        after={"status": ReminderStatus.SENT.value, "sent_at": str(reminder.sent_at)},
    )
    db.commit()
    return _reminder_out(db, reminder)


def _promise_out(db: Session, promise: PaymentPromise) -> PromiseOut:
    student = db.get(Student, promise.student_id)
    assert student is not None
    return PromiseOut(
        id=promise.id,
        school_id=promise.school_id,
        student_id=promise.student_id,
        student_name=f"{student.last_name} {student.first_name}",
        promised_date=promise.promised_date,
        amount=promise.amount,
        status=promise.status,
        note=promise.note,
        closed_by=promise.closed_by,
        closed_at=promise.closed_at,
    )


def create_promise(
    db: Session, school_id: uuid.UUID, user_id: uuid.UUID, payload: PromiseCreate
) -> PromiseOut:
    """Enregistrer une promesse ; statut manuel, sans rapprochement automatique."""
    _student(db, school_id, payload.student_id)
    promise = PaymentPromise(
        school_id=school_id,
        student_id=payload.student_id,
        promised_date=payload.promised_date,
        amount=payload.amount,
        status=PromiseStatus.PENDING,
        note=payload.note,
    )
    db.add(promise)
    db.flush()
    log_audit(
        db,
        action="PROMISE_CREATED",
        entity="payment_promise",
        entity_id=str(promise.id),
        school_id=school_id,
        user_id=user_id,
        after={
            "student_id": str(promise.student_id),
            "promised_date": str(promise.promised_date),
            "amount": promise.amount,
        },
    )
    db.commit()
    return _promise_out(db, promise)


def _scoped_promise(db: Session, school_id: uuid.UUID, promise_id: uuid.UUID) -> PaymentPromise:
    promise = db.get(PaymentPromise, promise_id)
    if promise is None or promise.school_id != school_id:
        raise ApiError(404, "PROMISE_NOT_FOUND", "Promesse introuvable")
    return promise


def list_promises(
    db: Session,
    school_id: uuid.UUID,
    *,
    student_id: uuid.UUID | None = None,
    status: PromiseStatus | None = None,
    due_only: bool = False,
    page: int = 1,
    page_size: int = 50,
) -> Paginated[PromiseOut]:
    """Liste des promesses, avec rappel du caissier à la date promise."""
    requete = select(PaymentPromise).where(PaymentPromise.school_id == school_id)
    if student_id is not None:
        requete = requete.where(PaymentPromise.student_id == student_id)
    if status is not None:
        requete = requete.where(PaymentPromise.status == status)
    if due_only:
        requete = requete.where(
            PaymentPromise.status == PromiseStatus.PENDING,
            PaymentPromise.promised_date <= datetime.now(UTC).date(),
        )
    total = db.scalar(select(func.count()).select_from(requete.subquery())) or 0
    promises = list(
        db.scalars(
            requete.order_by(PaymentPromise.promised_date, PaymentPromise.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return Paginated(
        items=[_promise_out(db, promise) for promise in promises],
        total=int(total),
        page=page,
        page_size=page_size,
    )


def update_promise(
    db: Session,
    school_id: uuid.UUID,
    user_id: uuid.UUID,
    promise_id: uuid.UUID,
    payload: PromiseUpdate,
) -> PromiseOut:
    """Modifier une promesse encore pendante."""
    promise = _scoped_promise(db, school_id, promise_id)
    if promise.status is not PromiseStatus.PENDING:
        raise ApiError(409, "PROMISE_CLOSED", "Une promesse clôturée n'est plus modifiable")
    avant = {
        "promised_date": str(promise.promised_date),
        "amount": promise.amount,
        "note": promise.note,
    }
    for champ in ("promised_date", "amount", "note"):
        valeur = getattr(payload, champ)
        if valeur is not None:
            setattr(promise, champ, valeur)
    db.flush()
    log_audit(
        db,
        action="PROMISE_UPDATED",
        entity="payment_promise",
        entity_id=str(promise.id),
        school_id=school_id,
        user_id=user_id,
        before=avant,
        after={
            "promised_date": str(promise.promised_date),
            "amount": promise.amount,
            "note": promise.note,
        },
    )
    db.commit()
    return _promise_out(db, promise)


def close_promise(
    db: Session,
    school_id: uuid.UUID,
    user_id: uuid.UUID,
    promise_id: uuid.UUID,
    payload: PromiseClose,
) -> PromiseOut:
    """Clôture manuelle : le statut n'est pas déduit d'un paiement (décision M5)."""
    promise = _scoped_promise(db, school_id, promise_id)
    if promise.status is not PromiseStatus.PENDING:
        raise ApiError(409, "PROMISE_CLOSED", "Cette promesse est déjà clôturée")
    avant = {"status": promise.status.value}
    promise.status = PromiseStatus(payload.status)
    promise.closed_by = user_id
    promise.closed_at = utcnow()
    if payload.note is not None:
        promise.note = payload.note
    db.flush()
    log_audit(
        db,
        action="PROMISE_CLOSED",
        entity="payment_promise",
        entity_id=str(promise.id),
        school_id=school_id,
        user_id=user_id,
        before=avant,
        after={"status": promise.status.value, "note": promise.note},
    )
    db.commit()
    return _promise_out(db, promise)


def current_academic_year(db: Session, school_id: uuid.UUID) -> AcademicYear | None:
    """Année courante, ou à défaut la plus récente."""
    annee = db.scalar(
        select(AcademicYear).where(
            AcademicYear.school_id == school_id, AcademicYear.is_current.is_(True)
        )
    )
    if annee is not None:
        return annee
    return db.scalar(
        select(AcademicYear)
        .where(AcademicYear.school_id == school_id)
        .order_by(AcademicYear.start_date.desc(), AcademicYear.id)
    )


def period_bounds(period: DashboardPeriod, today: date | None = None) -> tuple[date, date]:
    """Périodes calendaires : jour, semaine lundi→dimanche, mois civil."""
    jour = today or datetime.now(UTC).date()
    if period is DashboardPeriod.DAY:
        return jour, jour
    if period is DashboardPeriod.WEEK:
        debut = jour - timedelta(days=jour.weekday())
        return debut, debut + timedelta(days=6)
    debut = jour.replace(day=1)
    return debut, debut.replace(day=calendar.monthrange(debut.year, debut.month)[1])


ATTENDU_EXPR = func.greatest(StudentFee.amount_due - StudentFee.discount_amount, 0)


def _rate_rows(
    db: Session, school_id: uuid.UUID, year_id: uuid.UUID, group: str
) -> list[RateRowOut]:
    """Taux de recouvrement par classe ou par niveau pour l'année courante."""
    if group == "classroom":
        colonne_id, colonne_nom = Classroom.id, Classroom.name
    else:
        colonne_id, colonne_nom = Level.id, Level.name
    requete = (
        select(
            colonne_id,
            colonne_nom,
            func.coalesce(func.sum(ATTENDU_EXPR), 0),
            func.coalesce(func.sum(StudentFee.amount_paid), 0),
        )
        .select_from(Enrollment)
        .join(Classroom, Classroom.id == Enrollment.classroom_id)
        .join(Level, Level.id == Classroom.level_id)
        .outerjoin(
            StudentFee,
            (StudentFee.enrollment_id == Enrollment.id)
            & (StudentFee.status != StudentFeeStatus.CANCELLED),
        )
        .where(
            Enrollment.school_id == school_id,
            Enrollment.academic_year_id == year_id,
        )
        .group_by(colonne_id, colonne_nom)
        .order_by(colonne_nom)
    )
    lignes = []
    for entite_id, nom, attendu, encaisse in db.execute(requete).all():
        attendu = int(attendu)
        encaisse = int(encaisse)
        lignes.append(
            RateRowOut(
                entity_id=entite_id,
                name=str(nom),
                expected_amount=attendu,
                collected_amount=encaisse,
                outstanding_amount=attendu - encaisse,
                recovery_rate=round(encaisse / attendu * 100, 2) if attendu else 0.0,
            )
        )
    return lignes


def _collected_between(db: Session, school_id: uuid.UUID, debut: date, fin: date) -> int:
    """Encaissements valides dont la date tombe dans la période calendaire."""
    debut_dt = datetime.combine(debut, datetime.min.time(), tzinfo=UTC)
    fin_dt = datetime.combine(fin, datetime.max.time(), tzinfo=UTC)
    return int(
        db.scalar(
            select(func.coalesce(func.sum(Payment.amount), 0)).where(
                Payment.school_id == school_id,
                Payment.status == PaymentStatus.VALID,
                Payment.paid_at >= debut_dt,
                Payment.paid_at <= fin_dt,
            )
        )
        or 0
    )


def _largest_overdue(db: Session, school_id: uuid.UUID, limit: int = 5) -> list[RankedOverdueOut]:
    """Plus gros impayés échus, tous élèves confondus."""
    today = datetime.now(UTC).date()
    requete = (
        select(
            Student.id,
            Student.matricule,
            Student.last_name,
            Student.first_name,
            func.coalesce(func.sum(SOLDE_EXPR), 0).label("solde"),
        )
        .join(Enrollment, Enrollment.student_id == Student.id)
        .join(StudentFee, StudentFee.enrollment_id == Enrollment.id)
        .where(
            StudentFee.school_id == school_id,
            StudentFee.status != StudentFeeStatus.CANCELLED,
            StudentFee.due_date < today,
            SOLDE_EXPR > 0,
        )
        .group_by(Student.id, Student.matricule, Student.last_name, Student.first_name)
        .order_by(func.sum(SOLDE_EXPR).desc())
        .limit(limit)
    )
    resultats = []
    for identifiant, matricule, nom, prenom, solde in db.execute(requete).all():
        resultats.append(
            RankedOverdueOut(
                student_id=identifiant,
                matricule=str(matricule),
                student_name=f"{nom} {prenom}",
                classroom_name=None,
                amount=int(solde),
            )
        )
    return resultats


def _count(db: Session, stmt) -> int:
    return int(db.scalar(stmt) or 0)


def _school_counts(db: Session, school_id: uuid.UUID, year_id: uuid.UUID | None) -> dict[str, int]:
    from app.core.roles import Role
    from app.models.user import User

    if year_id:
        students = _count(
            db,
            select(func.count(func.distinct(Enrollment.student_id))).where(
                Enrollment.school_id == school_id,
                Enrollment.academic_year_id == year_id,
            ),
        )
        classrooms = _count(
            db,
            select(func.count(Classroom.id)).where(
                Classroom.school_id == school_id,
                Classroom.academic_year_id == year_id,
            ),
        )
    else:
        students = _count(db, select(func.count(Student.id)).where(Student.school_id == school_id))
        classrooms = _count(
            db, select(func.count(Classroom.id)).where(Classroom.school_id == school_id)
        )
    teachers = _count(
        db,
        select(func.count(User.id)).where(User.school_id == school_id, User.role == Role.TEACHER),
    )
    parents = _count(
        db,
        select(func.count(User.id)).where(User.school_id == school_id, User.role == Role.PARENT),
    )
    return {
        "students_count": students,
        "teachers_count": teachers,
        "parents_count": parents,
        "classrooms_count": classrooms,
    }


def dashboard_summary(
    db: Session, school_id: uuid.UUID, period: DashboardPeriod
) -> DashboardSummaryOut:
    """Synthèse du directeur : attendu, encaissé, impayé et taux par classe/niveau."""
    annee = current_academic_year(db, school_id)
    debut, fin = period_bounds(period)
    if annee is None:
        counts = _school_counts(db, school_id, None)
        return DashboardSummaryOut(
            period=period,
            period_start=debut,
            period_end=fin,
            expected_amount=0,
            collected_amount=0,
            outstanding_amount=0,
            recovery_rate=0.0,
            collected_today=_collected_between(db, school_id, *period_bounds(DashboardPeriod.DAY)),
            collected_week=_collected_between(db, school_id, *period_bounds(DashboardPeriod.WEEK)),
            collected_month=_collected_between(
                db, school_id, *period_bounds(DashboardPeriod.MONTH)
            ),
            **counts,
            largest_overdue=[],
            by_classroom=[],
            by_level=[],
        )
    classes = _rate_rows(db, school_id, annee.id, "classroom")
    niveaux = _rate_rows(db, school_id, annee.id, "level")
    attendu = sum(ligne.expected_amount for ligne in classes)
    encaisse = sum(ligne.collected_amount for ligne in classes)
    counts = _school_counts(db, school_id, annee.id)
    return DashboardSummaryOut(
        period=period,
        period_start=debut,
        period_end=fin,
        expected_amount=attendu,
        collected_amount=encaisse,
        outstanding_amount=attendu - encaisse,
        recovery_rate=round(encaisse / attendu * 100, 2) if attendu else 0.0,
        collected_today=_collected_between(db, school_id, *period_bounds(DashboardPeriod.DAY)),
        collected_week=_collected_between(db, school_id, *period_bounds(DashboardPeriod.WEEK)),
        collected_month=_collected_between(db, school_id, *period_bounds(DashboardPeriod.MONTH)),
        **counts,
        largest_overdue=_largest_overdue(db, school_id),
        by_classroom=classes,
        by_level=niveaux,
    )


def dashboard_by_classroom(
    db: Session, school_id: uuid.UUID, period: DashboardPeriod
) -> DashboardByClassroomOut:
    """Détail des recouvrements par classe pour l'année courante."""
    annee = current_academic_year(db, school_id)
    debut, fin = period_bounds(period)
    return DashboardByClassroomOut(
        period=period,
        period_start=debut,
        period_end=fin,
        rows=_rate_rows(db, school_id, annee.id, "classroom") if annee else [],
    )
