"""
Export Ileya26 dev registrations — one Word-compatible .doc per location (no access codes).

Usage:
  python manage.py export_ileya26_registrations_doc --output-dir ~/Downloads/ileya26_dev_by_location
"""

from __future__ import annotations

import html
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand

from ileyaorders.management.commands.export_ileya26_registrations_pdf import (
    _dedupe,
    _location_label,
)
from ileyaorders.models import Ileya26DevRegistration


def _safe_filename(location: str) -> str:
    name = re.sub(r'[<>:"/\\|?*]', "", location).strip()
    return name or "Unknown"


def _word_doc_html(title: str, location: str, rows: list[Ileya26DevRegistration]) -> str:
    generated = datetime.now().strftime("%Y-%m-%d %H:%M")
    body_rows = []
    for i, reg in enumerate(sorted(rows, key=lambda x: x.full_name.lower()), start=1):
        body_rows.append(
            "<tr>"
            f"<td>{i}</td>"
            f"<td>{html.escape((reg.full_name or '').strip())}</td>"
            f"<td>{html.escape((reg.phone_number or '').strip())}</td>"
            f"<td>{html.escape((reg.orders or '').strip() or '-')}</td>"
            f"<td>{html.escape((reg.livestock_tags or '').strip() or '-')}</td>"
            "</tr>"
        )

    table_body = "\n".join(body_rows) if body_rows else (
        '<tr><td colspan="5">No registrations</td></tr>'
    )

    return f"""<!DOCTYPE html>
<html xmlns:o="urn:schemas-microsoft-com:office:office"
      xmlns:w="urn:schemas-microsoft-com:office:word">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<!--[if gte mso 9]>
<xml>
  <w:WordDocument>
    <w:View>Print</w:View>
    <w:Zoom>100</w:Zoom>
  </w:WordDocument>
</xml>
<![endif]-->
<style>
  body {{ font-family: Arial, sans-serif; font-size: 11pt; }}
  h1 {{ font-size: 16pt; color: #333; }}
  .meta {{ font-size: 10pt; color: #666; margin-bottom: 12px; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border: 1px solid #333; padding: 6px 8px; vertical-align: top; }}
  th {{ background: #f0f0f0; font-weight: bold; }}
</style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <p class="meta">Location: <strong>{html.escape(location)}</strong> &nbsp;|&nbsp;
  {len(rows)} registration(s) &nbsp;|&nbsp; Generated {generated}<br>
  Access codes are not included in this export.</p>
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>Full name</th>
        <th>Phone</th>
        <th>Orders</th>
        <th>Livestock tags</th>
      </tr>
    </thead>
    <tbody>
{table_body}
    </tbody>
  </table>
</body>
</html>
"""


def _write_location_doc(location: str, rows: list[Ileya26DevRegistration], output_dir: Path) -> Path:
    fname = f"ileya26_{_safe_filename(location)}.doc"
    path = output_dir / fname
    content = _word_doc_html(f"Ileya26 Dev — {location}", location, rows)
    path.write_text(content, encoding="utf-8")
    return path


class Command(BaseCommand):
    help = "Export Ileya26 dev registrations to one .doc file per location (no access codes)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--output-dir",
            type=str,
            default="",
            help="Directory for .doc files (default: ileya26_dev_by_location_<timestamp> in cwd)",
        )

    def handle(self, *args, **options):
        regs = list(Ileya26DevRegistration.objects.all())
        unique = _dedupe(regs)
        grouped: dict[str, list[Ileya26DevRegistration]] = defaultdict(list)
        for reg in unique:
            grouped[_location_label(reg)].append(reg)

        out_dir_raw = options["output_dir"].strip()
        if out_dir_raw:
            output_dir = Path(out_dir_raw).expanduser().resolve()
        else:
            output_dir = Path.cwd() / f"ileya26_dev_by_location_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        output_dir.mkdir(parents=True, exist_ok=True)

        loc_order = [label for _, label in Ileya26DevRegistration.Location.choices]
        locations = sorted(
            grouped.keys(),
            key=lambda loc: (loc_order.index(loc) if loc in loc_order else 999, loc),
        )

        written = []
        for location in locations:
            path = _write_location_doc(location, grouped[location], output_dir)
            written.append((location, len(grouped[location]), path))

        removed = len(regs) - len(unique)
        self.stdout.write(
            self.style.SUCCESS(
                f"Wrote {len(written)} document(s) to {output_dir} "
                f"({len(unique)} registrations, {removed} duplicates removed from {len(regs)} rows)."
            )
        )
        for location, count, path in written:
            self.stdout.write(f"  {path.name}: {location} ({count})")
