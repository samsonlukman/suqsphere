"""
Generate a printable QR for https://suqsphere.com/get-app/ with Suqsphere logo in the center.
"""
from pathlib import Path

import qrcode
from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image


class Command(BaseCommand):
    help = "Write marketing/get-app-qr.png (QR to /get-app/ with logo overlay)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--url",
            default="https://suqsphere.com/get-app/",
            help="URL encoded in the QR (default: production get-app)",
        )
        parser.add_argument(
            "--output",
            default="",
            help="Output PNG path (default: <BASE_DIR>/marketing/get-app-qr.png)",
        )

    def handle(self, *args, **options):
        url = (options["url"] or "").strip()
        base = Path(settings.BASE_DIR)
        out = Path(options["output"]) if options["output"] else base / "marketing" / "get-app-qr.png"
        out.parent.mkdir(parents=True, exist_ok=True)

        logo_path = base / "static" / "landing" / "logo.png"
        if not logo_path.is_file():
            logo_path = base / "static" / "landing" / "favicon.png"
        if not logo_path.is_file():
            self.stderr.write(f"No logo at {logo_path}")
            return

        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=2,
        )
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#111111", back_color="#ffffff").convert("RGBA")

        logo = Image.open(logo_path).convert("RGBA")
        w, h = img.size
        logo_max = max(w, h) // 4
        logo.thumbnail((logo_max, logo_max), Image.Resampling.LANCZOS)
        lw, lh = logo.size
        pad = 12
        box = Image.new("RGBA", (lw + pad * 2, lh + pad * 2), (255, 255, 255, 255))
        box.paste(logo, (pad, pad), logo)
        bx, by = box.size
        pos = ((w - bx) // 2, (h - by) // 2)
        img.paste(box, pos, box)

        img.convert("RGB").save(out, format="PNG", optimize=True)
        self.stdout.write(self.style.SUCCESS(f"Wrote {out}"))
