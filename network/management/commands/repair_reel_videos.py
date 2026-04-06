"""
Re-run ffmpeg normalization on existing reels (e.g. after deploying HEVC→H.264 fix).

Run on the **production** server (SSH), not from your laptop unless DATABASE points at prod:

  python manage.py repair_reel_videos --last 3
  python manage.py repair_reel_videos --ids 101 102 103
  python manage.py repair_reel_videos --last 3 --force   # re-encode even if already H.264
"""

import os

from django.core.management.base import BaseCommand

from network.models import Reel
from network.utils.video_transcode import (
    _probe_video_codec_name,
    _probe_video_dimensions,
    normalize_reel_video_for_playback,
)


class Command(BaseCommand):
    help = "Re-encode reel video files to H.264 / max 720p using the same pipeline as new uploads."

    def add_arguments(self, parser):
        parser.add_argument("--ids", nargs="+", type=int, help="Reel primary keys")
        parser.add_argument("--last", type=int, default=0, help="Process N most recent reels")
        parser.add_argument(
            "--force",
            action="store_true",
            help="Re-encode even when codec already looks playable (corrupt/strange files)",
        )

    def handle(self, *args, **options):
        ids = options.get("ids") or []
        last_n = options.get("last") or 0
        force = options.get("force") or False

        if ids:
            qs = Reel.objects.filter(pk__in=ids).order_by("-timestamp")
        elif last_n > 0:
            qs = Reel.objects.order_by("-timestamp")[:last_n]
        else:
            self.stderr.write("Provide --ids or --last N")
            return

        for reel in qs:
            path = getattr(reel.video, "path", None)
            if not path:
                self.stdout.write(self.style.WARNING(f"Reel {reel.pk}: no file path, skip"))
                continue
            if not os.path.exists(path):
                self.stdout.write(self.style.ERROR(f"Reel {reel.pk}: file missing on disk: {path}"))
                continue

            before = _probe_video_codec_name(path)
            dims = _probe_video_dimensions(path)
            h = dims[1] if dims else "?"
            self.stdout.write(f"Reel {reel.pk}: codec={before} height={h} path={path}")

            ok = normalize_reel_video_for_playback(path, always_reencode=force)
            if ok:
                after = _probe_video_codec_name(path)
                self.stdout.write(self.style.SUCCESS(f"  -> re-encoded OK, codec now={after}"))
            else:
                self.stdout.write(
                    self.style.WARNING(
                        "  -> skipped (already OK for players) or ffmpeg/ffprobe missing/failed — use --force to force re-encode"
                    )
                )
