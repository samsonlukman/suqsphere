"""
Simple batch email sender for SuqSphere.

Reads recipients from: email_campaign/batches/batch_1.csv (etc)
CSV must have a header row with column: email

Usage (from suqsphere-backend/):
  python email_campaign/send_batch.py --batch 1 --subject "We miss you on SuqSphere"
  python email_campaign/send_batch.py --batch 1 --subject "We miss you on SuqSphere" --confirm

  Downtime notice (AWS / service issue):
  python email_campaign/send_batch.py --batch 1 --downtime --subject "SuqSphere: Service update – we're on it" --confirm
"""

import argparse
import csv
import os
from email.mime.image import MIMEImage
from pathlib import Path
from typing import List, Optional


PLAY_STORE_URL = "https://play.google.com/store/apps/details?id=com.app.suqsphere"
SCRIPT_DIR = Path(__file__).resolve().parent
SENDER_DISPLAY_NAME = "Suqsphere"

# Preset message for AWS/service downtime notice
DOWNTIME_MESSAGE = """Hello,

We're currently experiencing downtime due to an issue on AWS's side.

We're working on it and monitoring the situation. Service will be restored once AWS resolves the issue.

We apologize for the inconvenience and thank you for your patience.

SuqSphere Team"""


def setup_django() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project4.settings")
    import django  # runtime import

    django.setup()


def _find_project_root() -> Path:
    # If this file is at suqsphere-backend/email_campaign/send_batch.py
    # then the project root is one level up.
    return SCRIPT_DIR.parent


def find_batch_file(batch_number: int) -> Path:
    """
    Looks for batch_1.csv or batch_001.csv in (first that exists):
      - email_campaign/batches/
      - email_campaign/out/batches/
      - project_root/batches/   (where split_into_batches.py writes when run from project root)
    """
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
        f"Batch file not found for batch {batch_number}. Tried in:\n"
        f"  - {SCRIPT_DIR / 'batches'}\n"
        f"  - {SCRIPT_DIR / 'out' / 'batches'}\n"
        f"  - {_find_project_root() / 'batches'}\n"
        "Create a CSV with header 'email' and name it batch_1.csv (or run split_into_batches.py first)."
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

    # de-dup preserve order
    seen = set()
    unique: List[str] = []
    for e in recipients:
        if e in seen:
            continue
        seen.add(e)
        unique.append(e)
    return unique


def render_html(message: str, *, logo_cid: Optional[str]) -> str:
    safe = (
        (message or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )

    logo_html = ""
    if logo_cid:
        logo_html = f"""
        <div style="margin:2px 0 12px;">
          <img src="cid:{logo_cid}" alt="SuqSphere" width="120" style="display:block; max-width:120px; height:auto;" />
        </div>
        """

    return f"""\
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>SuqSphere</title>
  </head>
  <body style="margin:0; padding:0; background:#f7f3ea; font-family: Arial, Helvetica, sans-serif;">
    <div style="max-width:640px; margin:0 auto; padding:18px;">
      <div style="background:#4b2e1f; color:#fff; padding:18px 18px 14px; border-radius:14px 14px 0 0;">
        {logo_html}
        <div style="font-size:18px; font-weight:900; letter-spacing:0.2px;">SuqSphere</div>
        <div style="margin-top:6px; font-size:13px; color:#f7c948;">Ethical Social • Escrow Marketplace • Gigs & Jobs</div>
      </div>

      <div style="background:#ffffff; padding:18px; border-radius:0 0 14px 14px; border:1px solid #eadfce; border-top:none;">
        <div style="font-size:16px; line-height:1.55; color:#1a1a1a;">
          {safe}
        </div>

        <div style="margin-top:16px;">
          <a href="https://suqsphere.com/" style="display:inline-block; background:#1f7a3a; color:#fff; text-decoration:none; padding:12px 14px; border-radius:12px; font-weight:900; font-size:14px;">
            Open SuqSphere
          </a>
          <a href="{PLAY_STORE_URL}" style="display:inline-block; margin-left:10px; background:#f7c948; color:#4b2e1f; text-decoration:none; padding:12px 14px; border-radius:12px; font-weight:900; font-size:14px;">
            Reinstall from Google Play
          </a>
        </div>

        <div style="margin-top:18px; font-size:11px; color:#777; line-height:1.5;">
          You are receiving this email because you have an account on SuqSphere.
          If you don’t want reminders, reply to this email with “STOP”.
        </div>
      </div>
    </div>
  </body>
</html>
"""


def render_text(message: str) -> str:
    return (
        "SuqSphere\n"
        "Ethical Social • Escrow Marketplace • Gigs & Jobs\n\n"
        f"{(message or '').strip()}\n\n"
        "Open SuqSphere: https://suqsphere.com/\n"
        f"Reinstall (Google Play): {PLAY_STORE_URL}\n\n"
        "If you don’t want reminders, reply with STOP.\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, required=True, help="Batch number (e.g. 1 for batch_1.csv).")
    parser.add_argument("--subject", required=True, help="Email subject.")
    parser.add_argument(
        "--message",
        default=(
            "Hello,\n\n"
            "We miss you on SuqSphere.\n\n"
            "Please post today and join conversations so we can keep the community alive.\n\n"
            "Thank you,\n"
            "SuqSphere Team"
        ),
        help="Message body (plain text).",
    )
    parser.add_argument(
        "--downtime",
        action="store_true",
        help="Use preset message: downtime due to AWS, we're working on it, service restored when AWS is fixed.",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Actually send the email. If omitted, runs dry-run (no email sent).",
    )
    args = parser.parse_args()

    if args.downtime:
        args.message = DOWNTIME_MESSAGE

    batch_file = find_batch_file(args.batch)
    recipients = load_recipients(batch_file)
    if not recipients:
        raise SystemExit("No emails found in batch file.")

    # Ensure Django settings import works even when running from inside email_campaign/
    project_root = _find_project_root()
    if str(project_root) not in os.sys.path:
        os.sys.path.insert(0, str(project_root))

    setup_django()
    from django.conf import settings
    from django.core.mail import EmailMultiAlternatives, get_connection

    from_email_addr = getattr(settings, "DEFAULT_FROM_EMAIL", None) or getattr(settings, "EMAIL_HOST_USER", None)
    if not from_email_addr:
        raise SystemExit("Missing DEFAULT_FROM_EMAIL/EMAIL_HOST_USER in Django settings.")

    # Ensure the inbox shows a friendly sender name (instead of "support")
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

    html = render_html(args.message, logo_cid=logo_cid)
    text = render_text(args.message)

    if not args.confirm:
        print("DRY RUN (no email sent)")
        print(f"- Batch file: {batch_file}")
        print(f"- Recipients: {len(recipients)}")
        print(f"- From: {from_email}")
        print(f"- Subject: {args.subject}")
        print(f"- Logo: {'found' if logo_bytes else 'not found (sending without logo)'}")
        print("Run again with --confirm to actually send.")
        return

    # Send ONE email with BCC (recommended for your '100 at a time' limit)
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

    print(f"Sent to {len(recipients)} recipients (BCC).")


if __name__ == "__main__":
    main()

