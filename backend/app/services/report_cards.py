"""Calcul des bulletins (serveur) et rendu PDF simple A4 (Lot 3)."""

from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from uuid import UUID

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.models.academic import Classroom, Term
from app.models.grades import Grade, Subject
from app.models.student import Enrollment, Student
from app.schemas.grades import GradeLineOut, ReportCardOut


def _q(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def build_report_card(
    db: Session, *, school_id: UUID, student_id: UUID, term_id: UUID
) -> ReportCardOut:
    term = db.get(Term, term_id)
    student = db.get(Student, student_id)
    if term is None or term.school_id != school_id:
        raise ApiError(404, "TERM_NOT_FOUND", "Période introuvable.")
    if student is None or student.school_id != school_id:
        raise ApiError(404, "STUDENT_NOT_FOUND", "Élève introuvable.")

    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.school_id == school_id,
            Enrollment.student_id == student.id,
            Enrollment.academic_year_id == term.academic_year_id,
        )
    )
    if enrollment is None:
        raise ApiError(404, "ENROLLMENT_NOT_FOUND", "Inscription introuvable pour cette période.")
    classroom = db.get(Classroom, enrollment.classroom_id)
    if classroom is None:
        raise ApiError(404, "CLASSROOM_NOT_FOUND", "Classe introuvable.")

    subjects = list(
        db.scalars(
            select(Subject)
            .where(
                Subject.school_id == school_id,
                Subject.academic_year_id == term.academic_year_id,
                (
                    (Subject.classroom_id == classroom.id)
                    | ((Subject.level_id == classroom.level_id) & (Subject.classroom_id.is_(None)))
                ),
            )
            .order_by(Subject.name)
        ).all()
    )
    grades = {
        g.subject_id: g
        for g in db.scalars(
            select(Grade).where(
                Grade.school_id == school_id,
                Grade.student_id == student.id,
                Grade.term_id == term.id,
            )
        ).all()
    }
    lines: list[GradeLineOut] = []
    total = Decimal("0")
    coef_sum = 0
    for subject in subjects:
        grade = grades.get(subject.id)
        value = grade.value if grade else None
        if value is not None:
            total += Decimal(value) * subject.coefficient
            coef_sum += subject.coefficient
        lines.append(
            GradeLineOut(
                subject_id=subject.id,
                subject_name=subject.name,
                coefficient=subject.coefficient,
                value=value,
                appreciation=grade.appreciation if grade else None,
            )
        )

    average = _q(total / coef_sum) if coef_sum else None

    # rang sur la classe (moyenne pondérée, même matières de portée)
    classmates = list(
        db.scalars(
            select(Enrollment).where(
                Enrollment.school_id == school_id,
                Enrollment.classroom_id == classroom.id,
                Enrollment.academic_year_id == term.academic_year_id,
            )
        ).all()
    )
    averages: list[tuple[UUID, Decimal]] = []
    for enr in classmates:
        st_grades = {
            g.subject_id: g.value
            for g in db.scalars(
                select(Grade).where(
                    Grade.school_id == school_id,
                    Grade.student_id == enr.student_id,
                    Grade.term_id == term.id,
                )
            ).all()
        }
        t = Decimal("0")
        c = 0
        for subject in subjects:
            val = st_grades.get(subject.id)
            if val is not None:
                t += Decimal(val) * subject.coefficient
                c += subject.coefficient
        if c:
            averages.append((enr.student_id, _q(t / c)))
    averages.sort(key=lambda x: x[1], reverse=True)
    rank = None
    current_rank = 0
    last_avg: Decimal | None = None
    for idx, (sid, avg) in enumerate(averages, start=1):
        if last_avg is None or avg != last_avg:
            current_rank = idx
            last_avg = avg
        if sid == student.id:
            rank = current_rank
            break

    general = None
    if average is not None:
        if average >= Decimal("16"):
            general = "Très bien"
        elif average >= Decimal("14"):
            general = "Bien"
        elif average >= Decimal("12"):
            general = "Assez bien"
        elif average >= Decimal("10"):
            general = "Passable"
        else:
            general = "Insuffisant"

    return ReportCardOut(
        student_id=student.id,
        student_name=f"{student.last_name} {student.first_name}",
        matricule=student.matricule,
        classroom_name=classroom.name,
        term_label=term.name,
        lines=lines,
        average=average,
        rank=rank,
        class_size=len(classmates),
        general_appreciation=general,
    )


def render_report_card_pdf(card: ReportCardOut) -> bytes:
    buf = BytesIO()
    pdf = canvas.Canvas(buf, pagesize=A4)
    _w, h = A4
    y = h - 50
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(40, y, _latin("BULLETIN SCOLAIRE"))
    y -= 24
    pdf.setFont("Helvetica", 10)
    for line in [
        f"Eleve : {card.student_name} ({card.matricule})",
        f"Classe : {card.classroom_name} | Periode : {card.term_label}",
        (
            f"Moyenne : {card.average if card.average is not None else '-'} / 20"
            f" | Rang : {card.rank or '-'} / {card.class_size}"
        ),
        f"Appreciation : {card.general_appreciation or '-'}",
    ]:
        pdf.drawString(40, y, _latin(line))
        y -= 16
    y -= 8
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(40, y, "Matiere")
    pdf.drawString(260, y, "Coef")
    pdf.drawString(320, y, "Note/20")
    pdf.drawString(390, y, "Appreciation")
    y -= 14
    pdf.setFont("Helvetica", 9)
    for row in card.lines:
        if y < 60:
            pdf.showPage()
            y = h - 50
            pdf.setFont("Helvetica", 9)
        pdf.drawString(40, y, _latin(row.subject_name)[:35])
        pdf.drawString(260, y, str(row.coefficient))
        pdf.drawString(320, y, str(row.value) if row.value is not None else "-")
        pdf.drawString(390, y, _latin(row.appreciation or "-")[:28])
        y -= 14
    pdf.showPage()
    pdf.save()
    return buf.getvalue()


def _latin(text: str) -> str:
    return text.encode("latin-1", "replace").decode("latin-1")
