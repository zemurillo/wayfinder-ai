---
name: wayfinder-itinerary-pdf
description: Use when generating or changing a Wayfinder travel-itinerary PDF; preserve the layout and color palette of the Barcelona 11-day reference PDF.
---

# Wayfinder itinerary PDFs

When creating or changing a travel-itinerary PDF in this repository, follow
[`generated_pdfs/roteiro-barcelona-11-dias-89db0f8c3dbf.pdf`](../../../generated_pdfs/roteiro-barcelona-11-dias-89db0f8c3dbf.pdf)
as the visual reference. First inspect the reference and
[`api/application/agents/pdf_generator.py`](../../../api/application/agents/pdf_generator.py)
if the requested work involves the PDF layout.

## Required visual identity

Keep the reference's clean, readable Wayfinder style: a dark navy cover, a
compact trip-details panel, clear day-by-day sections, restrained accent
colors, subtle borders, and a consistent footer. Preserve this palette and
its existing roles:

| Color | Use |
|---|---|
| `#15324B` | Cover background and strong headings |
| `#2563EB` | Day headings, numbered items, and times |
| `#0F766E` | Section headings and bullet accents |
| `#EFF6FF` | Day-heading cards |
| `#F0FDFA` | Trip details and subsection cards |
| `#64748B` | Muted footer text |
| `#DBE5EF` | Borders and dividers |
| `#243447` | Main body text |
| `#DBEAFE` | Cover subtitle |

Retain the existing US Letter page size (612 × 792 pt), 48 pt side margins,
50 pt top margin, and 48 pt bottom margin. Keep the typography hierarchy
(24 pt cover title, 13 pt day headings, 11 pt section headings, 9.5 pt body,
8 pt footer), spacing, card treatments, and footer with the Wayfinder label and
page number. Do not introduce a competing palette, cover style, or PDF template.

## Implementation rules

- Reuse `generate_itinerary_pdf` in `api/application/agents/pdf_generator.py`
  and the existing `gerar_pdf_roteiro` tool. Do not create a second PDF
  generator or bypass the shared tool for itinerary PDFs.
- Keep itinerary content structured with day headings, short section labels,
  paragraphs, and lists so the existing renderer can apply its day cards,
  section cards, and bullet styling.
- Preserve the generator's filename format and configured output directory.
- Change layout or colors only when the user explicitly requests a redesign.
  If a requested change conflicts with the reference, follow the user's
  specific request for that change and keep the rest of the design consistent.
- When changing the renderer, generate a sample PDF and inspect it against the
  reference. Check color usage, hierarchy, page breaks, legibility, and that
  content is not clipped before considering the work complete.
