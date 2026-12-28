"""PDF export via optional reportlab; plain fallback documents the gap."""
from __future__ import annotations
import io


def to_pdf(lines: list[str], title: str = "Report") -> bytes:
    try:
        from reportlab.pdfgen import canvas
    except ImportError:
        raise RuntimeError("reportlab is not installed; PDF export unavailable")
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    y = 800
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(40, y, title[:80])
    y -= 24
    pdf.setFont("Helvetica", 10)
    for line in lines or []:
        if y < 40:
            pdf.showPage()
            y = 800
        pdf.drawString(40, y, str(line)[:140])
        y -= 16
    pdf.save()
    return buffer.getvalue()
