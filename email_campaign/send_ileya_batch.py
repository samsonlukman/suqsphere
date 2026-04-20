"""
Ileya waitlist batch email only — pricing, food delivery, WhatsApp payment group.
Does not include feed / marketplace / gigs / reels CTAs.

Reads: email_campaign/batches/batch_N.csv (header row: email)

Usage (from suqsphere project root):
  python email_campaign/send_ileya_batch.py --batch 98 --subject "SuqSphere Ileya — pricing & payment"
  python email_campaign/send_ileya_batch.py --batch 98 --subject "..." --confirm
"""

from __future__ import annotations

import argparse
import csv
import os
from email.mime.image import MIMEImage
from pathlib import Path
from typing import List, Optional

BRAND_BROWN = "#654321"
BRAND_YELLOW = "#fee367"
BRAND_DARK_GREEN = "#354b32"
PAGE_BG = "#fbfaf7"
INK = "#1a1a1a"
MUTED = "#4a4540"

ILEYA_WHATSAPP_GROUP_URL = "https://chat.whatsapp.com/FI9itKJmPIv9TVTuvgCXJq"

SCRIPT_DIR = Path(__file__).resolve().parent
SENDER_DISPLAY_NAME = "Suqsphere"

DEFAULT_INTRO = """Hello,

Thank you for joining the SuqSphere Ileya waitlist. Below are the latest prices and how to pay — join our WhatsApp group to coordinate payment and delivery."""


def setup_django() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project4.settings")
    import django

    django.setup()


def _find_project_root() -> Path:
    return SCRIPT_DIR.parent


def find_batch_file(batch_number: int) -> Path:
    candidates = [
        SCRIPT_DIR / "batches",
        SCRIPT_DIR / "out" / "batches",
        _find_project_root() / "batches",
    ]
    for base in candidates:
        p1 = base / f"batch_{batch_number}.csv"
        p2 = base / f"batch_{batch_number:03d}.csv"
        if p1.exists():
            return p1
        if p2.exists():
            return p2
    raise FileNotFoundError(
        f"Batch file not found for batch {batch_number}. Tried email_campaign/batches/batch_{batch_number}.csv"
    )


def load_recipients(batch_file: Path) -> List[str]:
    recipients: List[str] = []
    with batch_file.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or "email" not in reader.fieldnames:
            raise ValueError("Batch CSV must have first row header 'email'.")
        for row in reader:
            e = (row.get("email") or "").strip().lower()
            if e:
                recipients.append(e)
    seen = set()
    unique: List[str] = []
    for e in recipients:
        if e in seen:
            continue
        seen.add(e)
        unique.append(e)
    return unique


def render_ileya_html(*, intro: str, logo_cid: Optional[str]) -> str:
    intro_safe = (
        (intro or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )
    wa = ILEYA_WHATSAPP_GROUP_URL
    logo_html = ""
    if logo_cid:
        logo_html = f"""
        <div style="margin:2px 0 12px;">
          <img src="cid:{logo_cid}" alt="SuqSphere" width="120" style="display:block; max-width:120px; height:auto;" />
        </div>
        """
    section = """
        <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="border-collapse:collapse; margin:14px 0 0;">
          <tr>
            <td style="padding:14px 16px; background:#fffef9; border:1px solid #e8dfc8; border-radius:12px;">
              <div style="font-size:15px; font-weight:800; color:{brown}; margin-bottom:8px;">Ram (least price)</div>
              <p style="margin:0; font-size:15px; line-height:1.55; color:{ink}; font-weight:800;">
                From <span style="color:{brown};">₦150,000</span>
              </p>
              <p style="margin:8px 0 0; font-size:14px; line-height:1.5; color:{muted};">
                Includes transport, feeding, and taking care of the ram. Feeding &amp; taking care: <strong>₦20,000</strong> (as part of this all‑in price).
              </p>
            </td>
          </tr>
          <tr><td style="height:10px;"></td></tr>
          <tr>
            <td style="padding:14px 16px; background:#fffef9; border:1px solid #e8dfc8; border-radius:12px;">
              <div style="font-size:15px; font-weight:800; color:{brown}; margin-bottom:8px;">Cow (least amount)</div>
              <p style="margin:0; font-size:15px; line-height:1.55; color:{ink}; font-weight:800;">
                From <span style="color:{brown};">₦400,000</span>
              </p>
              <p style="margin:8px 0 0; font-size:14px; line-height:1.5; color:{muted};">
                Includes transport, feeding, and logistics — <strong>₦70,000</strong> (transport, feeding &amp; logistics).
              </p>
            </td>
          </tr>
          <tr><td style="height:10px;"></td></tr>
          <tr>
            <td style="padding:14px 16px; background:#f0f7f0; border:1px solid #c8e0c8; border-radius:12px;">
              <div style="font-size:15px; font-weight:800; color:{green}; margin-bottom:6px;">Food items — free delivery</div>
              <p style="margin:0; font-size:14px; line-height:1.5; color:{ink};">
                We offer <strong>free delivery</strong> on food items such as rice, beans, ginger, garlic, and similar staples (as listed on our offer).
                <strong> Delivery costs is subject to change depending on Fuel/Diesel costs at the time of delivery.</strong>
              </p>
            </td>
          </tr>
          <tr><td style="height:14px;"></td></tr>
          <tr>
            <td style="padding:16px; background:{brown}; border-radius:12px; text-align:center;">
              <p style="margin:0 0 12px; font-size:14px; color:#fff; line-height:1.45;">
                <strong>Payment coordination</strong><br/>
                Join our WhatsApp group to arrange payment and get updates.
              </p>
              <a href="{wa}" style="display:inline-block; background:{yellow}; color:#1a1a1a; text-decoration:none; padding:14px 22px; border-radius:12px; font-weight:900; font-size:15px;">
                Join WhatsApp group
              </a>
            </td>
          </tr>
        </table>
    """.format(
        brown=BRAND_BROWN,
        green=BRAND_DARK_GREEN,
        ink=INK,
        muted=MUTED,
        yellow=BRAND_YELLOW,
        wa=wa,
    )

    return f"""\
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>SuqSphere — Ileya</title>
  </head>
  <body style="margin:0; padding:0; background:{PAGE_BG}; font-family: Arial, Helvetica, sans-serif;">
    <div style="max-width:640px; margin:0 auto; padding:18px;">
      <div style="background:{BRAND_BROWN}; color:#fff; padding:18px 18px 14px; border-radius:14px 14px 0 0;">
        {logo_html}
        <div style="font-size:18px; font-weight:900; letter-spacing:0.2px;">SuqSphere</div>
        <div style="margin-top:6px; font-size:13px; color:{BRAND_YELLOW};">Ileya · Livestock &amp; food</div>
      </div>

      <div style="background:#ffffff; padding:18px; border-radius:0 0 14px 14px; border:1px solid #e8dfc8; border-top:none;">
        <div style="font-size:16px; line-height:1.55; color:{INK};">
          {intro_safe}
        </div>
        {section}

        <div style="margin-top:18px; font-size:11px; color:#777; line-height:1.5;">
          You are receiving this email because you joined the SuqSphere Ileya waitlist.
          Questions? Reply to this email or use the WhatsApp group link above.
        </div>
      </div>
    </div>
  </body>
</html>
"""


def render_text_ileya(intro: str) -> str:
    return (
        "SuqSphere — Ileya\n\n"
        f"{(intro or '').strip()}\n\n"
        "Ram: from ₦150,000 (includes transport, feeding, taking care; feeding & care ₦20,000 as part of package).\n"
        "Cow: from ₦400,000 (includes transport, feeding, logistics — ₦70,000 for transport, feeding & logistics).\n"
        "Food items (rice, beans, ginger, garlic, etc.): free delivery.\n\n"
        "Payment — join WhatsApp group:\n"
        f"  {ILEYA_WHATSAPP_GROUP_URL}\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Send Ileya waitlist email batch only.")
    parser.add_argument("--batch", type=int, required=True, help="Batch number (e.g. 98 for batch_98.csv).")
    parser.add_argument("--subject", required=True, help="Email subject line.")
    parser.add_argument(
        "--message",
        default=None,
        help="Optional intro paragraph (default: built-in Ileya intro).",
    )
    parser.add_argument("--confirm", action="store_true", help="Send for real; omit for dry-run.")
    args = parser.parse_args()

    intro = args.message if args.message is not None else DEFAULT_INTRO
    batch_file = find_batch_file(args.batch)
    recipients = load_recipients(batch_file)
    if not recipients:
        raise SystemExit("No emails found in batch file.")

    project_root = _find_project_root()
    if str(project_root) not in os.sys.path:
        os.sys.path.insert(0, str(project_root))

    setup_django()
    from django.conf import settings
    from django.core.mail import EmailMultiAlternatives, get_connection

    from_email_addr = getattr(settings, "DEFAULT_FROM_EMAIL", None) or getattr(settings, "EMAIL_HOST_USER", None)
    if not from_email_addr:
        raise SystemExit("Missing DEFAULT_FROM_EMAIL/EMAIL_HOST_USER in Django settings.")

    if "<" in from_email_addr and ">" in from_email_addr:
        from_email = from_email_addr
    else:
        from_email = f"{SENDER_DISPLAY_NAME} <{from_email_addr}>"

    logo_path = SCRIPT_DIR / "logo.png"
    logo_bytes: Optional[bytes] = None
    logo_cid: Optional[str] = None
    if logo_path.exists():
        logo_bytes = logo_path.read_bytes()
        logo_cid = "suqsphere-logo"

    html = render_ileya_html(intro=intro, logo_cid=logo_cid)
    text = render_text_ileya(intro)

    if not args.confirm:
        print("DRY RUN (no email sent)")
        print(f"- Batch file: {batch_file}")
        print(f"- Recipients: {len(recipients)}")
        print(f"- From: {from_email}")
        print(f"- Subject: {args.subject}")
        print(f"- Template: Ileya only (no feed/marketplace/gigs/reels)")
        print(f"- Logo: {'found' if logo_bytes else 'not found'}")
        print("Run again with --confirm to send.")
        return

    connection = get_connection(fail_silently=False)
    msg = EmailMultiAlternatives(
        subject=args.subject,
        body=text,
        from_email=from_email,
        to=[from_email],
        bcc=recipients,
        connection=connection,
    )
    if logo_bytes and logo_cid:
        img = MIMEImage(logo_bytes, _subtype="png")
        img.add_header("Content-ID", f"<{logo_cid}>")
        img.add_header("Content-Disposition", "inline", filename="logo.png")
        msg.attach(img)
    msg.attach_alternative(html, "text/html")
    msg.send()
    print(f"Sent Ileya email to {len(recipients)} recipients (BCC).")


if __name__ == "__main__":
    main()
