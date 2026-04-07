"""
Send a marketplace promo push to all active users: four product image URLs in the data payload,
one hero image on the notification (Expo), body invites users to shop before sell-out.
Opens the Market tab when tapped.

Usage (production server, after deploy):
  cd /home/ubuntu/suqsphere && source venv/bin/activate
  python manage.py send_marketplace_promo_push

Dry run (no DB notifications, no pushes):
  python manage.py send_marketplace_promo_push --dry-run

Pick specific products (exactly 4 IDs, in order):
  python manage.py send_marketplace_promo_push --product-ids=12,34,56,78
"""
from django.core.management.base import BaseCommand, CommandError

from network.notifications.market_promo_broadcast import run_market_promo_broadcast


class Command(BaseCommand):
    help = "Send market promo push to all active users (4 products; opens Marketplace tab)"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show counts only; do not create notifications or send pushes",
        )
        parser.add_argument(
            "--product-ids",
            type=str,
            default="",
            help="Comma-separated product IDs (optional; default: top 4 featured/recent listings)",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        raw = (options["product_ids"] or "").strip()
        product_ids = None
        if raw:
            try:
                product_ids = [int(x.strip()) for x in raw.split(",") if x.strip()]
            except ValueError as e:
                raise CommandError(f"Invalid --product-ids: {e}") from e
            if len(product_ids) != 4:
                raise CommandError("Provide exactly 4 product IDs, or omit for auto-selection.")

        try:
            r = run_market_promo_broadcast(dry_run=dry_run, product_ids=product_ids)
        except ValueError as e:
            raise CommandError(str(e)) from e

        self.stdout.write(
            self.style.SUCCESS(
                f"Products: {r['products']}\n"
                f"Hero image URL: {r.get('hero_image') or '(none)'}\n"
                f"Active users: {r['users']}\n"
                f"Notifications (rows): {r['notifications']}\n"
                f"Dry run: {r.get('dry_run', False)}"
            )
        )
