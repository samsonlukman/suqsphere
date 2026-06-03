"""
Purge Celery broker queues and document replacing beat schedule (community automation).

Usage:
  python manage.py clear_celery_queues --purge
  python manage.py clear_celery_queues --purge --yes

Restart celery worker and beat after purging on production.
"""

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Purge Celery Redis queues (optional) and show beat schedule guidance"

    def add_arguments(self, parser):
        parser.add_argument(
            "--purge",
            action="store_true",
            help="Purge all tasks from the broker (destructive).",
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Skip confirmation prompt for --purge.",
        )

    def handle(self, *args, **options):
        broker = getattr(settings, "CELERY_BROKER_URL", "")
        self.stdout.write(f"Broker: {broker}")
        self.stdout.write("Beat schedule is defined in project4/settings.py CELERY_BEAT_SCHEDULE.")
        self.stdout.write(
            "Old tasks (AI motivation, market, Ramadan) were removed from the default schedule."
        )

        if not options["purge"]:
            self.stdout.write(self.style.WARNING("Pass --purge to empty Redis task queues."))
            return

        if not options["yes"]:
            self.stdout.write(
                self.style.WARNING("This removes ALL pending Celery tasks. Re-run with --yes to confirm.")
            )
            return

        try:
            from project4.celery import app

            purged = app.control.purge()
            self.stdout.write(self.style.SUCCESS(f"Purged queues (reports: {purged})."))
        except Exception as exc:
            self.stdout.write(self.style.ERROR(f"Purge failed: {exc}"))
            self.stdout.write("On server you can run: celery -A project4 purge -f")
