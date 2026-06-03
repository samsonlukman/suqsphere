"""
Create 20 community bot accounts, profiles, and 400 scheduled posts.

Normally not needed — Celery Beat runs ensure + publish automatically.
"""

from __future__ import annotations

from datetime import date

from django.core.management.base import BaseCommand
from django.utils import timezone

from network.community.bootstrap import (
    LAGOS,
    ensure_bots,
    schedule_posts,
)
from network.models import CommunityScheduledPost


class Command(BaseCommand):
    help = "Set up community bots and scheduled posts (optional; Celery does this automatically)"

    def add_arguments(self, parser):
        parser.add_argument("--start-date", type=str, default="", help="YYYY-MM-DD (Lagos)")
        parser.add_argument(
            "--reset-scheduled",
            action="store_true",
            help="Delete pending scheduled posts before creating new ones.",
        )

    def handle(self, *args, **options):
        start = date.fromisoformat(options["start_date"]) if options["start_date"] else None
        if not start:
            start = timezone.now().astimezone(LAGOS).date()

        if options["reset_scheduled"]:
            deleted, _ = CommunityScheduledPost.objects.filter(
                status=CommunityScheduledPost.Status.PENDING
            ).delete()
            self.stdout.write(self.style.WARNING(f"Deleted {deleted} pending scheduled posts."))

        bots = ensure_bots()
        created = schedule_posts(start)
        self.stdout.write(self.style.SUCCESS(f"Done. {bots} bots, {created} scheduled from {start}."))
