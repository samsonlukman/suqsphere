"""
Fix Unix modes on MEDIA_ROOT so nginx can read files (avoids 403 Forbidden on /media/).

Typical cause: ffmpeg normalization uses tempfile.mkstemp (0o600), or old uploads before
FILE_UPLOAD_PERMISSIONS was set.

Run on the production host:

  python manage.py fix_media_permissions
  python manage.py fix_media_permissions --dry-run
"""

import os

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "chmod files under MEDIA_ROOT to 0o644 and directories to 0o755 (nginx-readable)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print paths that would change, do not chmod",
        )

    def handle(self, *args, **options):
        dry = options["dry_run"]
        root = settings.MEDIA_ROOT
        if not root or not os.path.isdir(root):
            self.stderr.write(f"MEDIA_ROOT is not a directory: {root!r}")
            return

        files_fixed = dirs_fixed = 0
        for dirpath, dirnames, filenames in os.walk(root, topdown=False):
            for name in filenames:
                path = os.path.join(dirpath, name)
                if not os.path.isfile(path):
                    continue
                try:
                    mode = os.stat(path).st_mode & 0o777
                except OSError:
                    continue
                if mode == 0o644:
                    continue
                if dry:
                    self.stdout.write(f"would chmod 644 {path} (was {oct(mode)})")
                else:
                    try:
                        os.chmod(path, 0o644)
                        files_fixed += 1
                    except OSError as e:
                        self.stderr.write(f"chmod failed {path}: {e}")

            for name in dirnames:
                path = os.path.join(dirpath, name)
                if not os.path.isdir(path):
                    continue
                try:
                    mode = os.stat(path).st_mode & 0o777
                except OSError:
                    continue
                if mode == 0o755:
                    continue
                if dry:
                    self.stdout.write(f"would chmod 755 {path} (was {oct(mode)})")
                else:
                    try:
                        os.chmod(path, 0o755)
                        dirs_fixed += 1
                    except OSError as e:
                        self.stderr.write(f"chmod failed {path}: {e}")

        if dry:
            self.stdout.write(self.style.WARNING("Dry run only; no changes made."))
        else:
            self.stdout.write(
                self.style.SUCCESS(f"Updated {files_fixed} files, {dirs_fixed} directories under {root}")
            )
