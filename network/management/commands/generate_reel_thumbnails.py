"""
Management command to generate thumbnails for reels that have video but no thumbnail.
Uses ffmpeg to extract a frame at 1 second. Safe to run multiple times (idempotent for already-thumbnailed reels).
"""
import os
import tempfile
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db.models import Q
from network.models import Reel
from network.utils.video_transcode import generate_reel_thumbnail


class Command(BaseCommand):
    help = "Generate thumbnails for reels that have video but no thumbnail (for OG and grids)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only report how many reels would be processed, do not write thumbnails.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        reels = Reel.objects.filter(Q(thumbnail__isnull=True) | Q(thumbnail="")).exclude(video="").order_by("id")
        count = reels.count()
        if count == 0:
            self.stdout.write(self.style.SUCCESS("No reels need thumbnails. All reels already have thumbnails or no video."))
            return
        self.stdout.write(f"Found {count} reel(s) without thumbnails.")
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No thumbnails will be written."))
            return
        ok = 0
        err = 0
        for reel in reels:
            path = getattr(reel.video, "path", None)
            if not path or not os.path.exists(path):
                err += 1
                continue
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                tmp_path = tmp.name
            try:
                generated = False
                for at_sec in (1.0, 0.5, 0.0):
                    if generate_reel_thumbnail(path, tmp_path, at_seconds=at_sec):
                        generated = True
                        break
                if generated:
                    with open(tmp_path, "rb") as f:
                        reel.thumbnail.save(f"reel_{reel.id}_thumb.jpg", File(f), save=True)
                    ok += 1
                else:
                    err += 1
            except Exception as e:
                self.stdout.write(self.style.WARNING(f"Reel {reel.id}: {e}"))
                err += 1
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        self.stdout.write(self.style.SUCCESS(f"Generated {ok} thumbnail(s). Failed/skipped: {err}."))
