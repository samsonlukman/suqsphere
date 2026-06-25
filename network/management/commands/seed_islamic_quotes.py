from django.core.management.base import BaseCommand

from network.models import IslamicQuote
from network.notifications.islamic_quotes_seed import ISLAMIC_QUOTES


class Command(BaseCommand):
    help = "Load the Islamic quote pool (200 quotes). Skips if quotes already exist unless --force."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Delete existing quotes and reload the full seed list.",
        )

    def handle(self, *args, **options):
        existing = IslamicQuote.objects.count()
        if existing and not options["force"]:
            self.stdout.write(
                self.style.WARNING(
                    f"Pool already has {existing} quote(s). Use --force to replace."
                )
            )
            return

        if options["force"]:
            deleted, _ = IslamicQuote.objects.all().delete()
            self.stdout.write(f"Removed {deleted} existing quote(s).")

        rows = [
            IslamicQuote(text=q["text"], source=q.get("source", ""), category=q["category"])
            for q in ISLAMIC_QUOTES
        ]
        IslamicQuote.objects.bulk_create(rows, batch_size=100)
        self.stdout.write(
            self.style.SUCCESS(f"Seeded {len(rows)} Islamic quotes ({IslamicQuote.objects.count()} in pool).")
        )
