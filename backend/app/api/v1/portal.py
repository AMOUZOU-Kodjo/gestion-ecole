"""Portail parent (consultation) (Lot 4).

Hypothèse (D049): le compte parent est rattaché aux élèves via le parent/tuteur
(`guardian`) dont l'email ou le téléphone correspond au compte utilisateur.
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import current_school_id, get_db, require_roles
from app.core.errors import ApiError
from app.core.receipts import verify_url
from app.core.roles import Role
from app.core.structure import StudentFeeStatus
from app.models.academic import Classroom, Term
from app.models.fees import StudentFee
from app.models.grades import Attendance, Grade, Subject
from app.models.guardian import Guardian, StudentGuardian
from app.models.messages import Message
from app.models.payments import Payment, PaymentAllocation, Receipt
from app.models.school import School
from app.models.student import Enrollment, Student
from app.models.user import User
from app.services.followup import student_totals
from app.services.receipt_pdf import render_receipt_pdf
from app.services.report_cards import build_report_card, render_report_card_pdf

router = APIRouter(tags=["portal"])
DbSession = Annotated[Session, Depends(get_db)]
ParentUser = Annotated[User, Depends(require_roles(Role.PARENT))]
PortalUser = Annotated[User, Depends(require_roles(Role.PARENT, Role.STUDENT))]
SchoolId = Annotated[UUID, Depends(current_school_id)]


def _linked_student_ids(db: Session, *, school_id: UUID, user: User) -> list[UUID]:
    guardian_ids: list[UUID] = []
    if user.guardian_id is not None:
        guardian_ids.append(user.guardian_id)
    guardians = list(
        db.scalars(
            select(Guardian).where(
                Guardian.school_id == school_id,
                ((Guardian.email == user.email) | (Guardian.phone == user.phone)),
            )
        ).all()
    )
    guardian_ids.extend([g.id for g in guardians])
    guardian_ids = list(dict.fromkeys(guardian_ids))
    if not guardian_ids:
        return []
    links = list(
        db.scalars(
            select(StudentGuardian).where(
                StudentGuardian.school_id == school_id,
                StudentGuardian.guardian_id.in_(guardian_ids),
            )
        ).all()
    )
    return list({link.student_id for link in links})


def _require_linked_student(db: Session, *, school_id: UUID, user: User, student_id: UUID) -> None:
    if user.role == Role.STUDENT:
        if user.student_id != student_id:
            raise ApiError(403, "FORBIDDEN", "Accès refusé pour cet élève.")
        return
    if student_id not in _linked_student_ids(db, school_id=school_id, user=user):
        raise ApiError(403, "FORBIDDEN", "Accès refusé pour cet élève.")


@router.get("/portal/me")
def portal_me(db: DbSession, user: PortalUser, school_id: SchoolId) -> dict:
    guardians = list(
        db.scalars(
            select(Guardian).where(
                Guardian.school_id == school_id,
                ((Guardian.email == user.email) | (Guardian.phone == user.phone)),
            )
        ).all()
    )
    if user.role == Role.STUDENT and user.student_id is not None:
        student_ids = [user.student_id]
    else:
        student_ids = _linked_student_ids(db, school_id=school_id, user=user)
    students = (
        list(
            db.scalars(
                select(Student).where(Student.school_id == school_id, Student.id.in_(student_ids))
            ).all()
        )
        if student_ids
        else []
    )
    payments = (
        list(
            db.scalars(
                select(Payment)
                .where(Payment.school_id == school_id, Payment.student_id.in_(student_ids))
                .order_by(Payment.paid_at.desc())
                .limit(100)
            ).all()
        )
        if student_ids
        else []
    )
    payment_ids = [p.id for p in payments]
    receipts_by_payment = {
        r.payment_id: {"id": str(r.id), "number": r.number}
        for r in (
            db.scalars(
                select(Receipt).where(
                    Receipt.school_id == school_id, Receipt.payment_id.in_(payment_ids)
                )
            ).all()
            if payment_ids
            else []
        )
    }
    grades = (
        list(
            db.scalars(
                select(Grade)
                .where(Grade.school_id == school_id, Grade.student_id.in_(student_ids))
                .order_by(Grade.created_at.desc())
                .limit(200)
            ).all()
        )
        if student_ids
        else []
    )
    term_ids = list({g.term_id for g in grades})
    terms = {
        t.id: t
        for t in (
            db.scalars(select(Term).where(Term.school_id == school_id, Term.id.in_(term_ids))).all()
            if term_ids
            else []
        )
    }
    subjects = {
        s.id: s.name
        for s in (db.scalars(select(Subject).where(Subject.school_id == school_id)).all())
    }
    report_cards = []
    seen = set()
    for g in grades:
        key = (g.student_id, g.term_id)
        if key in seen:
            continue
        seen.add(key)
        term = terms.get(g.term_id)
        report_cards.append(
            {
                "student_id": str(g.student_id),
                "term_id": str(g.term_id),
                "term_label": term.name if term else "Période",
            }
        )
    attendances = (
        list(
            db.scalars(
                select(Attendance)
                .where(Attendance.school_id == school_id, Attendance.student_id.in_(student_ids))
                .order_by(Attendance.date.desc())
                .limit(200)
            ).all()
        )
        if student_ids
        else []
    )
    msg_filters = []
    if user.phone:
        msg_filters.append(Message.recipient_phone == user.phone)
    if student_ids:
        msg_filters.append(Message.student_id.in_(student_ids))
    messages = []
    if msg_filters:
        condition = msg_filters[0]
        for extra in msg_filters[1:]:
            condition = condition | extra
        messages = list(
            db.scalars(
                select(Message)
                .where(Message.school_id == school_id, condition)
                .order_by(Message.created_at.desc())
                .limit(100)
            ).all()
        )

    def student_out(s: Student) -> dict:
        total_due, total_paid, balance, overdue_amount, _fees = student_totals(db, school_id, s.id)
        return {
            "id": str(s.id),
            "matricule": s.matricule,
            "last_name": s.last_name,
            "first_name": s.first_name,
            "total_due": total_due,
            "total_paid": total_paid,
            "balance": balance,
            "overdue_amount": overdue_amount,
        }

    return {
        "guardian": (
            {"full_name": guardians[0].full_name, "phone": guardians[0].phone}
            if guardians
            else None
        ),
        "students": [student_out(s) for s in students],
        "payments": [
            {
                "id": str(p.id),
                "student_id": str(p.student_id),
                "amount": str(p.amount),
                "method": p.method.value,
                "status": p.status.value,
                "paid_at": p.paid_at.isoformat(),
                "receipt": receipts_by_payment.get(p.id),
            }
            for p in payments
        ],
        "grades": [
            {
                "id": str(g.id),
                "student_id": str(g.student_id),
                "term_id": str(g.term_id),
                "subject_name": subjects.get(g.subject_id),
                "value": str(g.value),
                "appreciation": g.appreciation,
            }
            for g in grades
        ],
        "report_cards": report_cards,
        "attendances": [
            {
                "id": str(a.id),
                "student_id": str(a.student_id),
                "date": a.date.isoformat(),
                "status": a.status.value,
                "note": a.note,
            }
            for a in attendances
        ],
        "messages": [
            {
                "id": str(m.id),
                "channel": m.channel.value,
                "body": m.body,
                "status": m.status.value,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ],
    }


@router.get("/portal/students/{student_id}/report-card.pdf")
def portal_report_card_pdf(
    student_id: UUID,
    term_id: UUID,
    db: DbSession,
    user: PortalUser,
    school_id: SchoolId,
) -> Response:
    _require_linked_student(db, school_id=school_id, user=user, student_id=student_id)
    card = build_report_card(db, school_id=school_id, student_id=student_id, term_id=term_id)
    content = render_report_card_pdf(card)
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="bulletin-{card.matricule}.pdf"'},
    )


@router.get("/portal/receipts/{receipt_id}/pdf")
def portal_receipt_pdf(
    receipt_id: UUID,
    db: DbSession,
    user: PortalUser,
    school_id: SchoolId,
) -> Response:
    receipt = db.get(Receipt, receipt_id)
    if receipt is None or receipt.school_id != school_id:
        raise ApiError(404, "RECEIPT_NOT_FOUND", "Reçu introuvable.")
    payment = db.get(Payment, receipt.payment_id)
    if payment is None:
        raise ApiError(404, "RECEIPT_NOT_FOUND", "Reçu introuvable.")
    _require_linked_student(db, school_id=school_id, user=user, student_id=payment.student_id)

    enrollment = db.get(Enrollment, payment.enrollment_id)
    student = db.get(Student, payment.student_id)
    school = db.get(School, school_id)
    if enrollment is None or student is None or school is None:
        raise ApiError(404, "RECEIPT_NOT_FOUND", "Reçu introuvable.")
    classroom = db.get(Classroom, enrollment.classroom_id)
    if classroom is None:
        raise ApiError(404, "RECEIPT_NOT_FOUND", "Reçu introuvable.")

    details = []
    lignes = list(
        db.scalars(
            select(PaymentAllocation).where(PaymentAllocation.payment_id == payment.id)
        ).all()
    )
    for ligne in lignes:
        fee = db.get(StudentFee, ligne.student_fee_id)
        if fee is not None:
            details.append((fee.label, ligne.amount))
    solde = sum(
        fee.amount_due - fee.amount_paid
        for fee in db.scalars(
            select(StudentFee).where(
                StudentFee.enrollment_id == enrollment.id,
                StudentFee.status != StudentFeeStatus.CANCELLED,
            )
        ).all()
    )

    contenu = render_receipt_pdf(
        school_name=school.name,
        school_address=school.address or "",
        school_phone=school.phone or "",
        receipt_header=school.receipt_header or school.name,
        number=receipt.number,
        issued_at=receipt.issued_at,
        student_name=f"{student.first_name} {student.last_name}",
        classroom_name=classroom.name,
        payer_name=payment.payer_name,
        method=payment.method,
        reference=payment.reference,
        amount=payment.amount,
        balance=solde,
        details=details,
        verify_url=verify_url(school_id, receipt.number),
        cancelled_at=receipt.cancelled_at,
    )
    return Response(
        content=contenu,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{receipt.number}.pdf"'},
    )
