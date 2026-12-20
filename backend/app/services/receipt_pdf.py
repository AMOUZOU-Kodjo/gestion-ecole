"""Génération à la demande d'un reçu A5, sans écriture sur le disque."""

from datetime import datetime
from io import BytesIO

import qrcode
from reportlab.lib.pagesizes import A5
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.core.finance import PaymentMethod


def render_receipt_pdf(
    *,
    school_name: str,
    school_address: str,
    school_phone: str,
    receipt_header: str,
    number: str,
    issued_at: datetime,
    student_name: str,
    classroom_name: str,
    payer_name: str,
    method: PaymentMethod,
    reference: str | None,
    amount: int,
    balance: int,
    details: list[tuple[str, int]],
    verify_url: str,
    cancelled_at: datetime | None,
) -> bytes:
    """Construire le PDF en mémoire ; le QR code pointe vers la vérification publique."""
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A5)
    largeur, hauteur = A5
    y = hauteur - 40

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(40, y, receipt_header or school_name)
    y -= 20
    pdf.setFont("Helvetica", 9)
    pdf.drawString(40, y, f"{school_address} - {school_phone}")
    y -= 30

    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(40, y, f"Recu {number}")
    y -= 18
    pdf.setFont("Helvetica", 9)
    pdf.drawString(40, y, f"Date : {issued_at:%d/%m/%Y %H:%M} UTC")
    y -= 22

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(40, y, "Eleve")
    pdf.drawString(180, y, "Classe")
    pdf.drawString(300, y, "Payeur")
    y -= 14
    pdf.setFont("Helvetica", 9)
    pdf.drawString(40, y, student_name[:34])
    pdf.drawString(180, y, classroom_name[:20])
    pdf.drawString(300, y, payer_name[:30])
    y -= 18
    pdf.drawString(
        40,
        y,
        f"Moyen : {method.value} - Reference : {reference or '-'}",
    )
    y -= 24

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(40, y, "Detail")
    pdf.drawRightString(largeur - 40, y, "Montant (FCFA)")
    y -= 14
    pdf.setFont("Helvetica", 9)
    for label, montant in details:
        if y < 150:
            pdf.showPage()
            y = hauteur - 40
        pdf.drawString(45, y, label[:52])
        pdf.drawRightString(largeur - 45, y, f"{montant}")
        y -= 13
    y -= 6
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(40, y, "Total paye")
    pdf.drawRightString(largeur - 40, y, f"{amount} FCFA")
    y -= 16
    pdf.drawString(40, y, "Solde restant")
    pdf.drawRightString(largeur - 40, y, f"{balance} FCFA")
    y -= 16
    pdf.setFont("Helvetica", 8)
    pdf.drawString(40, y, f"Numero verifiable : {number}")

    qr = qrcode.QRCode(box_size=3, border=1)
    qr.add_data(verify_url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")
    image_buffer = BytesIO()
    image.save(image_buffer, format="PNG")
    image_buffer.seek(0)
    pdf.drawImage(ImageReader(image_buffer), largeur - 100, 25, width=60, height=60)

    if cancelled_at is not None:
        pdf.setFont("Helvetica-Bold", 28)
        pdf.setFillColorRGB(0.72, 0.11, 0.11)
        pdf.drawCentredString(largeur / 2, hauteur / 2, "ANNULE")

    pdf.save()
    return buffer.getvalue()
