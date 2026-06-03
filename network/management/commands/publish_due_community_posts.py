"""
Optional manual catch-up (not required — Celery Beat runs every 15 minutes).

Usage: python manage.py publish_due_community_posts
"""

from django.core.management.base import BaseCommand

from network.community.bootstrap import ensure_community_automation, queue_due_posts


class Command(BaseCommand):
    help = "Queue due community posts (optional; Celery Beat handles this automatically)"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=0, help="Ignored; uses COMMUNITY_MAX_QUEUE_PER_RUN")

    def handle(self, *args, **options):
        ensure_community_automation()
        result = queue_due_posts()
        if result["queued"]:
            self.stdout.write(self.style.SUCCESS(f"Queued {result['queued']} publish task(s)."))
        else:
            self.stdout.write("No due community posts to publish.")
