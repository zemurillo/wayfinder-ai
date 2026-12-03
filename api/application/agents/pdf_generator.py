"""Geração segura e compartilhada de PDFs de itinerário."""

import re
import unicodedata
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_OUTPUT_DIRECTORY = _PROJECT_ROOT / "generated_pdfs"


def _safe_filename(destination: str) -> str:
    normalized = unicodedata.normalize("NFKD", destination)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")
    return slug or "destino"


def generate_itinerary_pdf(destination: str, days: int, content: str) -> Path:
    """Create an itinerary PDF under the repository's generated_pdfs directory."""
    if not destination.strip():
        raise ValueError("O destino do roteiro não pode ficar vazio.")
    if days <= 0:
        raise ValueError("A quantidade de dias deve ser maior que zero.")
    if not content.strip():
        raise ValueError("O conteúdo do roteiro não pode ficar vazio.")

    _OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    filepath = _OUTPUT_DIRECTORY / f"roteiro-{_safe_filename(destination)}-{days}-dias.pdf"
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "WayfinderTitle",
        parent=styles["Heading1"],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1E3A8A"),
        spaceAfter=20,
    )
    body_style = ParagraphStyle(
        "WayfinderBody",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        spaceAfter=8,
    )

    document = SimpleDocTemplate(
        str(filepath),
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )
    story = [
        Paragraph(
            f"Roteiro de viagem: {escape(destination)} ({days} dias)",
            title_style,
        ),
        Spacer(1, 12),
    ]
    for paragraph in content.splitlines():
        if paragraph.strip():
            formatted = escape(paragraph).replace("**", "")
            story.append(Paragraph(formatted, body_style))
        else:
            story.append(Spacer(1, 6))

    document.build(story)
    return filepath
