"""Geração segura e compartilhada de PDFs de itinerário."""

import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_OUTPUT_DIRECTORY = Path(
    os.getenv("WAYFINDER_PDF_DIR", str(_PROJECT_ROOT / "generated_pdfs"))
).resolve()
PDF_OUTPUT_DIRECTORY = _OUTPUT_DIRECTORY

_NAVY = colors.HexColor("#15324B")
_BLUE = colors.HexColor("#2563EB")
_TEAL = colors.HexColor("#0F766E")
_PALE_BLUE = colors.HexColor("#EFF6FF")
_PALE_TEAL = colors.HexColor("#F0FDFA")
_MUTED = colors.HexColor("#64748B")
_BORDER = colors.HexColor("#DBE5EF")


def _safe_filename(destination: str) -> str:
    normalized = unicodedata.normalize("NFKD", destination)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")
    return slug or "destino"


def _format_markdown(text: str) -> str:
    formatted = escape(text.strip())
    formatted = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", formatted)
    formatted = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", formatted)
    formatted = re.sub(r"__(.+?)__", r"<b>\1</b>", formatted)
    formatted = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)|(?<!_)_([^_]+)_(?!_)", _italic_markup, formatted)
    return formatted


def _italic_markup(match: re.Match[str]) -> str:
    return f"<i>{match.group(1) or match.group(2)}</i>"


def _plain_heading(text: str) -> str:
    heading = re.sub(r"^#{1,3}\s*", "", text.strip())
    heading = re.sub(r"^\d+[.)]\s*", "", heading)
    heading = re.sub(r"^\*\*(.+)\*\*$", r"\1", heading)
    heading = re.sub(r"^__(.+)__$", r"\1", heading)
    return heading.strip()


def _day_heading(text: str) -> bool:
    return bool(re.match(r"^(?:dia|day)\s+\d+\b", _plain_heading(text), re.I))


def _draw_page_chrome(canvas, document) -> None:
    canvas.saveState()
    width, height = letter
    canvas.setStrokeColor(_BORDER)
    canvas.setLineWidth(0.6)
    canvas.line(document.leftMargin, 34, width - document.rightMargin, 34)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(_MUTED)
    canvas.drawString(document.leftMargin, 22, "WAYFINDER  |  ROTEIRO DE VIAGEM")
    canvas.drawRightString(
        width - document.rightMargin,
        22,
        f"Página {document.page}",
    )
    canvas.restoreState()


def _content_flowables(content: str, styles, available_width: float) -> list:
    flowables = []
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            flowables.append(Spacer(1, 5))
            continue

        heading = re.match(r"^#{1,3}\s+(.+)$", line)
        plain_line = _plain_heading(line)
        day_heading = re.match(
            r"^(?:(?:\d+[.)])\s*)?(?:dia|day)\s+\d+\b.*$",
            plain_line,
            re.I,
        )
        if heading:
            title = _plain_heading(heading.group(1))
            is_day = _day_heading(title)
            title_style = (
                styles["WayfinderDayHeading"]
                if is_day
                else styles["WayfinderSectionHeading"]
            )
            card = Table(
                [[Paragraph(_format_markdown(title), title_style)]],
                colWidths=[available_width],
            )
            card.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), _PALE_BLUE if is_day else colors.white),
                        ("BOX", (0, 0), (-1, -1), 0.6, _BORDER),
                        ("LINEBEFORE", (0, 0), (0, -1), 3, _BLUE if is_day else _TEAL),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            flowables.extend([Spacer(1, 7), card, Spacer(1, 5)])
            continue
        if day_heading:
            card = Table(
                [[
                    Paragraph(
                        _format_markdown(plain_line),
                        styles["WayfinderDayHeading"],
                    )
                ]],
                colWidths=[available_width],
            )
            card.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), _PALE_BLUE),
                        ("BOX", (0, 0), (-1, -1), 0.6, _BORDER),
                        ("LINEBEFORE", (0, 0), (0, -1), 3, _BLUE),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            flowables.extend([Spacer(1, 7), card, Spacer(1, 5)])
            continue

        section_label = re.match(r"^([^:]{2,45}):$", plain_line)
        if section_label:
            card = Table(
                [[
                    Paragraph(
                        _format_markdown(section_label.group(1)),
                        styles["WayfinderSectionHeading"],
                    )
                ]],
                colWidths=[available_width],
            )
            card.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), _PALE_TEAL),
                        ("BOX", (0, 0), (-1, -1), 0.5, _BORDER),
                        ("LINEBEFORE", (0, 0), (0, -1), 2, _TEAL),
                        ("LEFTPADDING", (0, 0), (-1, -1), 9),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ]
                )
            )
            flowables.extend([Spacer(1, 5), card, Spacer(1, 3)])
            continue

        bullet = re.match(r"^(?:[-*+]\s+|[•●▪◦]\s+|[–—]\s+)(.+)$", line)
        numbered = re.match(r"^(\d+[.)])\s+(.+)$", line)
        if bullet:
            flowables.append(
                Paragraph(
                    f'<font color="#0F766E">•</font>  {_format_markdown(bullet.group(1))}',
                    styles["WayfinderBullet"],
                )
            )
        elif numbered:
            flowables.append(
                Paragraph(
                    f'<font color="#2563EB"><b>{numbered.group(1)}</b></font>  '
                    f"{_format_markdown(numbered.group(2))}",
                    styles["WayfinderBullet"],
                )
            )
        else:
            time_prefix = re.match(r"^(\d{1,2}[:h]\d{2}\s*(?:[-–—].*)?)$", line)
            formatted = _format_markdown(line)
            if time_prefix:
                formatted = f'<font color="#2563EB"><b>{formatted}</b></font>'
            flowables.append(Paragraph(formatted, styles["WayfinderBody"]))

    return flowables


def generate_itinerary_pdf(destination: str, days: int, content: str) -> Path:
    """Create a formatted itinerary PDF under the configured output directory."""
    if not destination.strip():
        raise ValueError("O destino do roteiro não pode ficar vazio.")
    if days <= 0:
        raise ValueError("A quantidade de dias deve ser maior que zero.")
    if not content.strip():
        raise ValueError("O conteúdo do roteiro não pode ficar vazio.")

    _OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    unique_id = os.urandom(6).hex()
    filepath = _OUTPUT_DIRECTORY / (
        f"roteiro-{_safe_filename(destination)}-{days}-dias-{unique_id}.pdf"
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "WayfinderCoverTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=24,
            leading=29,
            textColor=colors.white,
            alignment=TA_CENTER,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            "WayfinderCoverSubtitle",
            parent=styles["Normal"],
            fontSize=11,
            leading=15,
            textColor=colors.HexColor("#DBEAFE"),
            alignment=TA_CENTER,
        )
    )
    styles.add(
        ParagraphStyle(
            "WayfinderDayHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=_NAVY,
            spaceAfter=0,
        )
    )
    styles.add(
        ParagraphStyle(
            "WayfinderSectionHeading",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=15,
            textColor=_TEAL,
            spaceAfter=0,
        )
    )
    styles.add(
        ParagraphStyle(
            "WayfinderBody",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=colors.HexColor("#243447"),
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            "WayfinderBullet",
            parent=styles["WayfinderBody"],
            leftIndent=12,
            firstLineIndent=-9,
            spaceAfter=4,
        )
    )

    document = SimpleDocTemplate(
        str(filepath),
        pagesize=letter,
        rightMargin=48,
        leftMargin=48,
        topMargin=50,
        bottomMargin=48,
        title=f"Roteiro de viagem - {destination}",
        author="Wayfinder AI",
    )
    width = letter[0] - document.leftMargin - document.rightMargin
    cover = Table(
        [
            [Paragraph("✈  WAYFINDER", styles["WayfinderCoverSubtitle"])],
            [Spacer(1, 8)],
            [Paragraph(escape(destination), styles["WayfinderCoverTitle"])],
            [
                Paragraph(
                    f"SEU ROTEIRO PERSONALIZADO  •  {days} "
                    f"{'DIA' if days == 1 else 'DIAS'}",
                    styles["WayfinderCoverSubtitle"],
                )
            ],
        ],
        colWidths=[width],
    )
    cover.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _NAVY),
                ("BOX", (0, 0), (-1, -1), 0, _NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 18),
                ("RIGHTPADDING", (0, 0), (-1, -1), 18),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    trip_info = Table(
        [[
            Paragraph(
                "<b>DESTINO</b><br/>" + escape(destination),
                styles["WayfinderBody"],
            ),
            Paragraph(
                f"<b>DURAÇÃO</b><br/>{days} {'dia' if days == 1 else 'dias'}",
                styles["WayfinderBody"],
            ),
            Paragraph(
                "<b>PREPARADO EM</b><br/>"
                + datetime.now().strftime("%d/%m/%Y"),
                styles["WayfinderBody"],
            ),
        ]],
        colWidths=[width * 0.42, width * 0.24, width * 0.34],
    )
    trip_info.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), _PALE_TEAL),
                ("BOX", (0, 0), (-1, -1), 0.6, _BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, _BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )

    story = [
        cover,
        Spacer(1, 12),
        trip_info,
        Spacer(1, 18),
        Paragraph("Seu roteiro", styles["WayfinderSectionHeading"]),
        Spacer(1, 7),
    ]
    story.extend(_content_flowables(content, styles, width))
    document.build(
        story,
        onFirstPage=_draw_page_chrome,
        onLaterPages=_draw_page_chrome,
    )
    return filepath
