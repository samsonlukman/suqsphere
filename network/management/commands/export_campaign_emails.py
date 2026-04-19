"""
Write all non-empty user emails to email_campaign/emails.csv (one column: email).

Uses the currently configured Django database (set DB_* in the environment for production PostgreSQL).
"""
import csv
import os

from django.conf import settings
from django.core.management.base import BaseCommand

from network.models import User


class Command(BaseCommand):
    help = "Export User emails to email_campaign/emails.csv"

    def handle(self, *args, **options):
        base = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        )
        out_dir = os.path.join(base, "email_campaign")
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "emails.csv")

        qs = User.objects.exclude(email__isnull=True).exclude(email="").values_list("email", flat=True)
        emails = list(qs.order_by("email"))
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["email"])
            for e in emails:
                w.writerow([e.strip()])

        db = settings.DATABASES["default"]
        hint = db.get("ENGINE", "").split(".")[-1]
        host = db.get("HOST") or "(sqlite file)"
        self.stdout.write(f"Database: {hint} host={host}")
        self.stdout.write(self.style.SUCCESS(f"Wrote {len(emails)} rows to {path}"))
