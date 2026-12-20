"""Exports CSV, XLSX et PDF des encaissements, impayés et situations (F7.2)."""

import csv
import uuid
from collections.abc import Sequence
from datetime import date, datetime
from io import BytesIO, StringIO

from openpyxl import Workbook
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.followup import ExportFormat
from app.models.academic import Classroom
from app.models.payments import Payment, Receipt
from app.models.student import Enrollment, Student
from app.schemas.followup import StatementOut
from app.services import followup

Cellule = str | int | date | datetime | None


def render_export(
    *,
    headers: Sequence[str],
    rows: Sequence[Sequence[Cellule]],
    title: str,
    filename: str,
    fmt: ExportFormat,
) -> tuple[bytes, str, str]:
    """Rendre un tableau dans le format demandé ; renvoie (contenu, MIME, nom)."""
    if fmt is ExportFormat.CSV:
        buffer = BytesIO()
        texte = StringIO()
        writer = csv.writer(texte, delimiter=";", lineterminator="\r\n")
        writer.writerow(headers)
        for row in rows:
            writer.writerow([_texte(cellule) for cellule in row])
        buffer.write(texte.getvalue().encode("utf-8"))
        return buffer.getvalue(), "text/csv; charset=utf-8", f"{filename}.csv"
    if fmt is ExportFormat.XLSX:
        classeur = Workbook()
        feuille = classeur.active
        feuille.title = "Export"
        feuille.append(list(headers))
        for row in rows:
            feuille.append([_xlsx_cellule(cellule) for cellule in row])
        buffer = BytesIO()
        classeur.save(buffer)
        classeur.close()
        return (
            buffer.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            f"{filename}.xlsx",
        )
    return _render_pdf(headers=headers, rows=rows, title=title, filename=filename)


def _xlsx_cellule(cellule: Cellule) -> Cellule:
    """Excel n'accepte pas les datetime conscients du fuseau horaire."""
    if isinstance(cellule, datetime) and cellule.tzinfo is not None:
        return cellule.replace(tzinfo=None)
    return cellule


def _texte(cellule: Cellule) -> str:
    """Représentation textuelle stable d'une cellule."""
    if cellule is None:
        return ""
    if isinstance(cellule, datetime):
        return cellule.strftime("%Y-%m-%d %H:%M")
    if isinstance(cellule, date):
        return cellule.isoformat()
    return str(cellule)


def _render_pdf(
    *,
    headers: Sequence[str],
    rows: Sequence[Sequence[Cellule]],
    title: str,
    filename: str,
) -> tuple[bytes, str, str]:
    """Tableau PDF simple, paginé, généré en mémoire."""
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=landscape(A4))
    largeur, hauteur = landscape(A4)
    y = hauteur - 40
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(40, y, _latin(title))
    y -= 24

    largeur_colonne = (largeur - 80) / max(len(headers), 1)
    pdf.setFont("Helvetica-Bold", 9)
    for index, entete in enumerate(headers):
        pdf.drawString(40 + index * largeur_colonne, y, _latin(entete)[:34])
    y -= 16

    pdf.setFont("Helvetica", 8)
    for ligne in rows:
        if y < 55:
            pdf.showPage()
            y = hauteur - 40
            pdf.setFont("Helvetica-Bold", 9)
            for index, entete in enumerate(headers):
                pdf.drawString(40 + index * largeur_colonne, y, _latin(entete)[:34])
            y -= 16
            pdf.setFont("Helvetica", 8)
        for index, cellule in enumerate(ligne):
            pdf.drawString(40 + index * largeur_colonne, y, _latin(_texte(cellule))[:34])
        y -= 12
    pdf.save()
    return buffer.getvalue(), "application/pdf", f"{filename}.pdf"


def _latin(texte: str) -> str:
    """Éviter un caractère non couvert par la police Helvetica."""
    return texte.encode("latin-1", "replace").decode("latin-1")


def payment_rows(db: Session, school_id: uuid.UUID) -> list[list[Cellule]]:
    """Lignes du journal des encaissements."""
    requete = (
        select(Payment, Receipt.number, Student, Classroom.name, Enrollment)
        .join(Receipt, Receipt.payment_id == Payment.id)
        .join(Student, Student.id == Payment.student_id)
        .join(Enrollment, Enrollment.id == Payment.enrollment_id)
        .join(Classroom, Classroom.id == Enrollment.classroom_id)
        .where(Payment.school_id == school_id)
        .order_by(Payment.paid_at.desc(), Payment.id)
    )
    return [
        [
            payment.paid_at,
            numero,
            f"{student.last_name} {student.first_name}",
            student.matricule,
            classe,
            payment.method.value,
            payment.reference,
            payment.payer_name,
            payment.amount,
            payment.status.value,
        ]
        for payment, numero, student, classe, _inscription in db.execute(requete).all()
    ]


def overdue_rows(
    db: Session,
    school_id: uuid.UUID,
    *,
    classroom_id: uuid.UUID | None = None,
    level_id: uuid.UUID | None = None,
    min_days_late: int = 0,
    min_amount: int | None = None,
    max_amount: int | None = None,
) -> list[list[Cellule]]:
    """Toutes les lignes d'impayés, sans limite de pagination."""
    resultats: list[list[Cellule]] = []
    page = 1
    while True:
        lot = followup.overdue(
            db,
            school_id,
            classroom_id=classroom_id,
            level_id=level_id,
            min_days_late=min_days_late,
            min_amount=min_amount,
            max_amount=max_amount,
            page=page,
            page_size=200,
        )
        for ligne in lot.items:
            resultats.append(
                [
                    ligne.matricule,
                    ligne.student_name,
                    ligne.classroom_name,
                    ligne.level_name,
                    ligne.fee_label,
                    ligne.due_date,
                    ligne.days_late,
                    ligne.amount_due,
                    ligne.amount_paid,
                    ligne.balance,
                ]
            )
        if len(resultats) >= lot.total or not lot.items:
            break
        page += 1
    return resultats


def statement_rows(etat: StatementOut) -> list[list[Cellule]]:
    """Lignes de la situation d'un élève : une ligne par échéance."""
    return [
        [
            etat.matricule,
            etat.student_name,
            etat.classroom_name,
            fee.label,
            fee.due_date,
            fee.amount_due,
            fee.discount_amount,
            fee.amount_paid,
            fee.balance,
            fee.status.value,
        ]
        for fee in etat.fees
    ]


PAYMENT_HEADERS = (
    "Date",
    "Recu",
    "Eleve",
    "Matricule",
    "Classe",
    "Moyen",
    "Reference",
    "Payeur",
    "Montant",
    "Statut",
)
OVERDUE_HEADERS = (
    "Matricule",
    "Eleve",
    "Classe",
    "Niveau",
    "Echeance",
    "Date due",
    "Jours de retard",
    "Du",
    "Paye",
    "Solde",
)
STATEMENT_HEADERS = (
    "Matricule",
    "Eleve",
    "Classe",
    "Echeance",
    "Date due",
    "Du",
    "Remise",
    "Paye",
    "Solde",
    "Statut",
)
