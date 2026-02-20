import json
import os
import shutil
import subprocess
import tempfile
from typing import Optional, Tuple


def _which(cmd: str) -> Optional[str]:
    return shutil.which(cmd)


def _probe_video_dimensions(path: str) -> Optional[Tuple[int, int]]:
    """
    Returns (width, height) using ffprobe, or None if unavailable.
    """
    ffprobe = _which("ffprobe")
    if not ffprobe:
        return None

    try:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "json",
                path,
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=30,
        )
        data = json.loads(proc.stdout or "{}")
        streams = data.get("streams") or []
        if not streams:
            return None
        w = int(streams[0].get("width") or 0)
        h = int(streams[0].get("height") or 0)
        if w > 0 and h > 0:
            return (w, h)
        return None
    except Exception:
        return None


def transcode_to_max_720p(path: str) -> bool:
    """
    If the video at `path` is taller than 720px, transcodes it to 720p (height=720, width=auto)
    and replaces the original file atomically.

    Returns True if transcoding happened, False otherwise (including if ffmpeg/ffprobe missing).
    """
    if not path or not os.path.exists(path):
        return False

    dims = _probe_video_dimensions(path)
    if not dims:
        # Can't probe (ffprobe missing or failed) -> skip safely
        return False

    width, height = dims
    if height <= 720:
        return False

    ffmpeg = _which("ffmpeg")
    if not ffmpeg:
        return False

    # Write to temp file in same filesystem, then replace
    directory = os.path.dirname(path)
    base = os.path.basename(path)
    name, ext = os.path.splitext(base)

    fd, tmp_path = tempfile.mkstemp(prefix=f"{name}_720p_", suffix=ext, dir=directory)
    os.close(fd)

    try:
        # Scale to 720p height, keep aspect ratio and ensure even width (-2).
        # +faststart helps streaming.
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-i",
                path,
                "-vf",
                "scale=-2:720",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-movflags",
                "+faststart",
                tmp_path,
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )

        # Replace original atomically
        os.replace(tmp_path, path)
        return True
    except Exception:
        # Cleanup temp on failure
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        return False


def generate_reel_thumbnail(video_path: str, output_path: str, at_seconds: float = 1.0) -> bool:
    """
    Extract a single frame from the video at `at_seconds` and save as JPEG to `output_path`.
    Uses ffmpeg. Returns True on success, False otherwise (e.g. ffmpeg missing or failure).
    """
    if not video_path or not os.path.exists(video_path):
        return False
    ffmpeg = _which("ffmpeg")
    if not ffmpeg:
        return False
    out_dir = os.path.dirname(output_path)
    if out_dir and not os.path.isdir(out_dir):
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError:
            return False
    try:
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-ss",
                str(at_seconds),
                "-i",
                video_path,
                "-vframes",
                "1",
                "-q:v",
                "2",
                "-f",
                "image2",
                output_path,
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=30,
        )
        return os.path.exists(output_path)
    except Exception:
        return False


