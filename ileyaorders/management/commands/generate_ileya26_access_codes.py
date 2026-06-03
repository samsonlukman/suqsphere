"""
Generate new SUQ-####### access codes for /ileya26-dev (skips codes already in DB).

Usage:
  python manage.py generate_ileya26_access_codes --count 50
  python manage.py generate_ileya26_access_codes --count 50 --dry-run
"""

from __future__ import annotations

import secrets

from django.core.management.base import BaseCommand
from django.db import transaction

from ileyaorders.models import Ileya26AccessCode


def _make_code() -> str:
    n = secrets.randbelow(10**7)
    return f"SUQ-{n:07d}"


class Command(BaseCommand):
    help = "Generate unique Ileya26 dev access codes (SUQ-#######)"

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=50, help="How many new codes to create")
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print codes only; do not save to the database",
        )

    def handle(self, *args, **options):
        count = max(1, int(options["count"]))
        dry_run = options["dry_run"]

        existing = set(Ileya26AccessCode.objects.values_list("code", flat=True))
        new_codes: list[str] = []
        attempts = 0
        max_attempts = count * 200

        while len(new_codes) < count and attempts < max_attempts:
            attempts += 1
            code = _make_code()
            if code in existing or code in new_codes:
                continue
            new_codes.append(code)

        if len(new_codes) < count:
            self.stderr.write(
                self.style.ERROR(
                    f"Could only generate {len(new_codes)} unique codes after {attempts} attempts."
                )
            )
            return

        if dry_run:
            for code in sorted(new_codes):
                self.stdout.write(code)
            self.stdout.write(self.style.WARNING(f"Dry run: {len(new_codes)} codes not saved."))
            return

        with transaction.atomic():
            Ileya26AccessCode.objects.bulk_create(
                [Ileya26AccessCode(code=c) for c in new_codes]
            )

        total = Ileya26AccessCode.objects.count()
        unused = Ileya26AccessCode.objects.filter(claimed_at__isnull=True).count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Created {len(new_codes)} new code(s). "
                f"Database now has {total} total ({unused} unused)."
            )
        )
        for code in sorted(new_codes):
            self.stdout.write(f"  {code}")
