"""
Export Lagos Rams location leads grouped by area (deduplicated) to PDF.

Usage:
  python manage.py export_lagos_rams_leads_pdf
  python manage.py export_lagos_rams_leads_pdf --output ~/Downloads/lagos_rams_leads.pdf
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand

from ileyaorders.models import LagosRamsLocationLead


def _normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("234") and len(digits) >= 13:
        digits = "0" + digits[3:]
    elif digits.startswith("234") and len(digits) >= 10:
        digits = "0" + digits[3:]
    return digits


def _dedupe_leads(leads: list[LagosRamsLocationLead]) -> list[LagosRamsLocationLead]:
    """Keep earliest row per normalized phone (global dedupe)."""
    by_phone: dict[str, LagosRamsLocationLead] = {}
    for lead in sorted(leads, key=lambda x: x.created_at):
        key = _normalize_phone(lead.phone_number)
        if not key or len(key) < 7:
            key = f"{lead.area}|{lead.full_name.strip().lower()}|{lead.phone_number}"
        if key not in by_phone:
            by_phone[key] = lead
    return list(by_phone.values())


def _pdf_safe(text: str) -> str:
    """Helvetica/latin-1 safe text for fpdf."""
    if not text:
        return ""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _area_label(lead: LagosRamsLocationLead) -> str:
    try:
        return lead.get_area_display()
    except Exception:
        return lead.area or "Unknown"


def _build_pdf(grouped: dict[str, list[LagosRamsLocationLead]], output: Path) -> None:
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise SystemExit("Install fpdf2: pip install fpdf2") from exc

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Lagos Rams Location Leads", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(
        0,
        6,
        _pdf_safe(
            f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} (Africa/Lagos) - duplicates removed"
        ),
        ln=True,
    )
    pdf.ln(4)

    area_order = [label for _, label in LagosRamsLocationLead.Area.choices]
    all_areas = sorted(
        grouped.keys(),
        key=lambda a: (area_order.index(a) if a in area_order else 999, a),
    )
    grand_total = sum(len(grouped[a]) for a in all_areas)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, f"Total unique leads: {grand_total}", ln=True)
    pdf.ln(3)

    for area in all_areas:
        rows = sorted(grouped[area], key=lambda x: x.full_name.lower())
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_fill_color(240, 240, 240)
        pdf.cell(0, 9, _pdf_safe(f"{area}  ({len(rows)} people)"), ln=True, fill=True)
        pdf.ln(2)

        pdf.set_font("Helvetica", "B", 9)
        col_w = (12, 88, 90)
        pdf.cell(col_w[0], 7, "#", border=1)
        pdf.cell(col_w[1], 7, "Full name", border=1)
        pdf.cell(col_w[2], 7, "Phone number", border=1, ln=True)

        pdf.set_font("Helvetica", "", 9)
        for i, lead in enumerate(rows, start=1):
            name = _pdf_safe((lead.full_name or "").strip()[:60])
            phone = _pdf_safe((lead.phone_number or "").strip()[:32])
            if pdf.get_y() > 270:
                pdf.add_page()
                pdf.set_font("Helvetica", "B", 13)
                pdf.cell(0, 8, _pdf_safe(f"{area} (continued)"), ln=True)
                pdf.set_font("Helvetica", "", 9)
            pdf.cell(col_w[0], 6, str(i), border=1)
            pdf.cell(col_w[1], 6, name, border=1)
            pdf.cell(col_w[2], 6, phone, border=1, ln=True)
        pdf.ln(5)

    output.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output))


class Command(BaseCommand):
    help = "Export Lagos Rams location leads to a PDF grouped by area"

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            type=str,
            default="",
            help="Output PDF path (default: ./lagos_rams_leads_<timestamp>.pdf)",
        )

    def handle(self, *args, **options):
        leads = list(LagosRamsLocationLead.objects.all())
        unique = _dedupe_leads(leads)
        grouped: dict[str, list[LagosRamsLocationLead]] = defaultdict(list)
        for lead in unique:
            grouped[_area_label(lead)].append(lead)

        out = options["output"].strip()
        if not out:
            out = f"lagos_rams_leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        output = Path(out).expanduser().resolve()

        _build_pdf(grouped, output)
        removed = len(leads) - len(unique)
        self.stdout.write(
            self.style.SUCCESS(
                f"Wrote {output} — {len(unique)} unique leads in {len(grouped)} areas "
                f"({removed} duplicates removed from {len(leads)} rows)."
            )
        )
