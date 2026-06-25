"""
Remove uploaded media files with dangerous extensions (SVG, HTML, etc.).

Usage:
  python manage.py purge_blocked_media --dry-run
  python manage.py purge_blocked_media
"""
import os

from django.conf import settings
from django.core.management.base import BaseCommand

from network.utils.upload_validation import BLOCKED_EXTENSIONS


class Command(BaseCommand):
    help = "Delete dangerous uploaded media files (SVG, HTML, etc.) from disk"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List files only; do not delete.",
        )

    def handle(self, *args, **options):
        media_root = getattr(settings, "MEDIA_ROOT", None)
        if not media_root or not os.path.isdir(media_root):
            self.stdout.write(self.style.ERROR("MEDIA_ROOT is not configured or missing."))
            return

        dry_run = options["dry_run"]
        removed = 0
        for dirpath, _dirnames, filenames in os.walk(media_root):
            for name in filenames:
                ext = os.path.splitext(name)[1].lower()
                if ext not in BLOCKED_EXTENSIONS:
                    continue
                path = os.path.join(dirpath, name)
                rel = os.path.relpath(path, media_root)
                if dry_run:
                    self.stdout.write(f"Would remove: {rel}")
                else:
                    try:
                        os.remove(path)
                        removed += 1
                        self.stdout.write(self.style.WARNING(f"Removed: {rel}"))
                    except OSError as exc:
                        self.stdout.write(self.style.ERROR(f"Failed {rel}: {exc}"))

        if dry_run:
            self.stdout.write(self.style.SUCCESS("Dry run complete."))
        else:
            self.stdout.write(self.style.SUCCESS(f"Done. Removed {removed} file(s)."))
