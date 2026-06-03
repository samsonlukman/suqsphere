"""
Export Ileya26 dev registrations grouped by location (no access codes).

Usage:
  python manage.py export_ileya26_registrations_pdf --output ~/Downloads/ileya26_registrations.pdf
"""

from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand

from ileyaorders.models import Ileya26DevRegistration


def _normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("234") and len(digits) >= 10:
        digits = "0" + digits[3:]
    return digits


def _pdf_safe(text: str) -> str:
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


def _dedupe(regs: list[Ileya26DevRegistration]) -> list[Ileya26DevRegistration]:
    by_phone: dict[str, Ileya26DevRegistration] = {}
    for reg in sorted(regs, key=lambda x: x.created_at):
        key = _normalize_phone(reg.phone_number)
        if not key or len(key) < 7:
            key = f"{reg.location}|{reg.full_name.strip().lower()}|{reg.phone_number}"
        if key not in by_phone:
            by_phone[key] = reg
    return list(by_phone.values())


def _location_label(reg: Ileya26DevRegistration) -> str:
    try:
        return reg.get_location_display()
    except Exception:
        return reg.location or "Unknown"


def _build_pdf(grouped: dict[str, list[Ileya26DevRegistration]], output: Path) -> None:
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise SystemExit("Install fpdf2: pip install fpdf2") from exc

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Ileya26 Dev Registrations", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(
        0,
        6,
        _pdf_safe(
            f"Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} - grouped by location (access codes excluded)"
        ),
        ln=True,
    )
    pdf.ln(3)

    loc_order = [label for _, label in Ileya26DevRegistration.Location.choices]
    locations = sorted(
        grouped.keys(),
        key=lambda loc: (loc_order.index(loc) if loc in loc_order else 999, loc),
    )
    total = sum(len(grouped[loc]) for loc in locations)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, f"Total unique registrations: {total}", ln=True)
    pdf.ln(2)

    col_w = (8, 42, 38, 95, 95)
    headers = ("#", "Full name", "Phone", "Orders", "Livestock tags")

    for location in locations:
        rows = sorted(grouped[location], key=lambda x: x.full_name.lower())
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_fill_color(240, 240, 240)
        pdf.cell(0, 8, _pdf_safe(f"{location}  ({len(rows)} people)"), ln=True, fill=True)
        pdf.ln(1)

        pdf.set_font("Helvetica", "B", 8)
        for w, h in zip(col_w, headers):
            pdf.cell(w, 6, h, border=1)
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        for i, reg in enumerate(rows, start=1):
            if pdf.get_y() > 185:
                pdf.add_page()
                pdf.set_font("Helvetica", "B", 12)
                pdf.cell(0, 7, _pdf_safe(f"{location} (continued)"), ln=True)
                pdf.set_font("Helvetica", "B", 8)
                for w, h in zip(col_w, headers):
                    pdf.cell(w, 6, h, border=1)
                pdf.ln()
                pdf.set_font("Helvetica", "", 8)

            name = _pdf_safe((reg.full_name or "").strip()[:50])
            phone = _pdf_safe((reg.phone_number or "").strip()[:28])
            orders = _pdf_safe((reg.orders or "").strip()[:120] or "-")
            tags = _pdf_safe((reg.livestock_tags or "").strip()[:120] or "-")

            x0, y0 = pdf.get_x(), pdf.get_y()
            pdf.cell(col_w[0], 6, str(i), border=1)
            pdf.cell(col_w[1], 6, name, border=1)
            pdf.cell(col_w[2], 6, phone, border=1)
            x_after = pdf.get_x()
            pdf.set_xy(x_after, y0)
            pdf.multi_cell(col_w[3], 6, orders, border=1)
            y1 = pdf.get_y()
            pdf.set_xy(x_after + col_w[3], y0)
            pdf.multi_cell(col_w[4], 6, tags, border=1)
            y2 = pdf.get_y()
            pdf.set_xy(x0, max(y1, y2))

        pdf.ln(4)

    output.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output))


class Command(BaseCommand):
    help = "Export Ileya26 dev registrations to PDF (grouped by location, no access codes)"

    def add_arguments(self, parser):
        parser.add_argument("--output", type=str, default="")

    def handle(self, *args, **options):
        regs = list(
            Ileya26DevRegistration.objects.select_related("access_code").all()
        )
        unique = _dedupe(regs)
        grouped: dict[str, list[Ileya26DevRegistration]] = defaultdict(list)
        for reg in unique:
            grouped[_location_label(reg)].append(reg)

        out = options["output"].strip() or f"ileya26_registrations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        output = Path(out).expanduser().resolve()

        _build_pdf(grouped, output)
        removed = len(regs) - len(unique)
        self.stdout.write(
            self.style.SUCCESS(
                f"Wrote {output} - {len(unique)} registrations in {len(grouped)} locations "
                f"({removed} duplicates removed from {len(regs)} rows). Access codes not included."
            )
        )
