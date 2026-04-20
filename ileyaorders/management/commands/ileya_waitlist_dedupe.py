"""
Deduplicate Ileya waitlist entries in the database (production: set DB_* in env).

- Keeps the oldest row per normalized phone (or per email if phone empty).
- Before deleting: writes name+phone backup and batch_98.csv (unique emails after dedupe).

Usage (from suqsphere project root, with venv + production .env):

  python manage.py ileya_waitlist_dedupe --dry-run
  python manage.py ileya_waitlist_dedupe

Copy files to your laptop with scp from the server if you ran this on EC2.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Sum

from ileyaorders.models import WaitlistEntry


def normalize_phone(phone: str) -> str:
    if not phone:
        return ""
    digits = "".join(c for c in str(phone) if c.isdigit())
    if not digits:
        return ""
    if digits.startswith("234") and len(digits) >= 13:
        digits = digits[-10:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) > 10:
        digits = digits[-10:]
    return digits


def dedupe_key(entry: WaitlistEntry) -> tuple[str, str]:
    p = normalize_phone(entry.phone_number)
    if p:
        return ("phone", p)
    e = (entry.email or "").strip().lower()
    if e:
        return ("email", e)
    return ("id", str(entry.pk))


class Command(BaseCommand):
    help = "Remove duplicate Ileya waitlist rows; export backup + batch_98.csv; print stats."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show duplicates and stats only; do not delete or overwrite exports.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        base = Path(settings.BASE_DIR)
        campaign = base / "email_campaign"
        batches = campaign / "batches"
        batches.mkdir(parents=True, exist_ok=True)

        backup_txt = campaign / "ileya_waitlist_names_phones_backup.txt"
        backup_csv = campaign / "ileya_waitlist_full_backup_before_dedupe.csv"
        batch_98 = batches / "batch_98.csv"

        qs = WaitlistEntry.objects.order_by("created_at", "pk")
        all_rows = list(qs)
        self.stdout.write(f"Total rows in DB: {len(all_rows)}")

        # Full backup (before any delete)
        with backup_txt.open("w", encoding="utf-8") as f:
            f.write("# full_name | phone_number | email | id | created_at\n")
            for e in all_rows:
                f.write(
                    f"{e.full_name}\t{e.phone_number}\t{e.email}\t{e.pk}\t{e.created_at.isoformat()}\n"
                )
        with backup_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "id",
                    "full_name",
                    "phone_number",
                    "email",
                    "location",
                    "ram_quantity",
                    "cow_quantity",
                    "created_at",
                ]
            )
            for e in all_rows:
                w.writerow(
                    [
                        e.pk,
                        e.full_name,
                        e.phone_number,
                        e.email,
                        e.location,
                        e.ram_quantity,
                        e.cow_quantity,
                        e.created_at.isoformat(),
                    ]
                )
        self.stdout.write(f"Wrote {backup_txt}")
        self.stdout.write(f"Wrote {backup_csv}")

        # Find duplicates: keep oldest per key
        seen: dict[tuple[str, str], WaitlistEntry] = {}
        to_delete: list[WaitlistEntry] = []
        for e in all_rows:
            key = dedupe_key(e)
            if key not in seen:
                seen[key] = e
            else:
                to_delete.append(e)

        self.stdout.write(f"Rows to remove (duplicates): {len(to_delete)}")
        if to_delete:
            for e in to_delete[:20]:
                self.stdout.write(
                    f"  DELETE pk={e.pk} name={e.full_name!r} phone={e.phone_number!r} created={e.created_at}"
                )
            if len(to_delete) > 20:
                self.stdout.write(f"  ... and {len(to_delete) - 20} more")

        if dry_run:
            self.stdout.write(self.style.WARNING("Dry run: no rows deleted; batch_98 not written."))
            delete_ids = {e.pk for e in to_delete}
            kept = [e for e in all_rows if e.pk not in delete_ids]
            self._print_stats_for_rows(kept, title="Estimated after dedupe (simulation)")
            return

        ids_to_delete = [e.pk for e in to_delete]
        with transaction.atomic():
            if ids_to_delete:
                WaitlistEntry.objects.filter(pk__in=ids_to_delete).delete()

        remaining = list(WaitlistEntry.objects.order_by("created_at", "pk"))
        emails = sorted({(e.email or "").strip().lower() for e in remaining if (e.email or "").strip()})
        with batch_98.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["email"])
            for em in emails:
                w.writerow([em])
        self.stdout.write(self.style.SUCCESS(f"Wrote {batch_98} ({len(emails)} unique emails)"))

        self._print_stats_live()

    def _print_stats_for_rows(self, rows: list, title: str) -> None:
        ram_sum = sum(e.ram_quantity for e in rows)
        cow_sum = sum(e.cow_quantity for e in rows)
        self.stdout.write(f"\n--- {title} ---")
        self.stdout.write(f"Total waitlist rows: {len(rows)}")
        self.stdout.write(f"Total ram units (sum of ram_quantity): {ram_sum}")
        self.stdout.write(f"Total cow units (sum of cow_quantity): {cow_sum}")
        for loc, label in [
            ("ilorin", "Ilorin"),
            ("osogbo", "Osogbo"),
            ("ibadan", "Ibadan"),
            ("lagos", "Lagos"),
        ]:
            c = sum(1 for e in rows if e.location == loc)
            self.stdout.write(f"  Entries from {label}: {c}")

    def _print_stats_after(self, kept_count: int, to_delete: list):
        self.stdout.write("\n--- Estimated after dedupe (if you run without --dry-run) ---")
        # approximate: can't know without re-query; dry-run only shows duplicate count
        self.stdout.write(f"Approximate remaining rows: {kept_count}")

    def _print_stats_live(self):
        qs = WaitlistEntry.objects.all()
        ram_sum = qs.aggregate(s=Sum("ram_quantity"))["s"] or 0
        cow_sum = qs.aggregate(s=Sum("cow_quantity"))["s"] or 0
        self.stdout.write("\n--- After deduplication ---")
        self.stdout.write(f"Total waitlist rows: {qs.count()}")
        self.stdout.write(f"Total ram units (sum of ram_quantity): {ram_sum}")
        self.stdout.write(f"Total cow units (sum of cow_quantity): {cow_sum}")
        for loc, label in [
            ("ilorin", "Ilorin"),
            ("osogbo", "Osogbo"),
            ("ibadan", "Ibadan"),
            ("lagos", "Lagos"),
        ]:
            c = qs.filter(location=loc).count()
            self.stdout.write(f"  Entries from {label}: {c}")
