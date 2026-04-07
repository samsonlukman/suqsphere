import json
import logging
import os
import shutil
import subprocess
import tempfile
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# Nginx (or any non-Django Unix user) serves MEDIA_ROOT; temp files from mkstemp are 0o600 → 403 Forbidden.
_MEDIA_FILE_MODE = 0o644


def ensure_media_file_world_readable(path: Optional[str]) -> None:
    """Set owner-read/write + world-read so the front-end web server can serve the file."""
    if not path or not os.path.isfile(path):
        return
    try:
        os.chmod(path, _MEDIA_FILE_MODE)
    except OSError:
        pass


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


def _probe_duration_seconds(path: str) -> Optional[float]:
    """Returns container duration in seconds, or None."""
    ffprobe = _which("ffprobe")
    if not ffprobe:
        return None
    try:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                path,
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=30,
        )
        line = (proc.stdout or "").strip().split("\n")[0].strip()
        if line:
            return float(line)
    except Exception:
        pass
    return None


def _has_audio_stream(path: str) -> bool:
    """
    True if ffprobe finds at least one audio stream.
    If ffprobe is missing or fails, returns True (keep legacy -c:a aac behavior).
    """
    ffprobe = _which("ffprobe")
    if not ffprobe:
        return True
    try:
        proc = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-select_streams",
                "a",
                "-show_entries",
                "stream=index",
                "-of",
                "csv=p=0",
                path,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=30,
        )
        return bool((proc.stdout or "").strip())
    except Exception:
        return True


def _probe_video_codec_name(path: str) -> Optional[str]:
    """e.g. h264, hevc, vp9 — used to decide if we must re-encode for mobile players."""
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
                "stream=codec_name",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                path,
            ],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=30,
        )
        line = (proc.stdout or "").strip().split("\n")[0].strip()
        return line or None
    except Exception:
        return None


def _codec_is_broadly_playable(codec: Optional[str]) -> bool:
    """H.264 / legacy mpeg4 in MP4 work on virtually all devices; HEVC/VP9/AV1 often do not in RN/expo-video."""
    if not codec:
        return False
    c = codec.lower().strip()
    return c in ("h264", "mpeg4", "mjpeg")


def normalize_reel_video_for_playback(path: str, *, always_reencode: bool = False) -> bool:
    """
    Normalize uploaded reel files for playback in the app and on the web:

    - If height > 720: scale to max 720px height (saves bandwidth).
    - If video codec is not H.264 (e.g. HEVC from newer iPhones): re-encode to H.264 + yuv420p
      at the same resolution — **this was missing before** and left HEVC in a .mp4, which often
      will not play in React Native / ExoPlayer even when resolution is already \"720p\".

    Audio: AAC when an audio stream exists, else -an (see _has_audio_stream).

    Replaces the original file atomically on success.
    Returns True if a new file was written, False if skipped or on failure.

    ``always_reencode=True`` (management repair): re-encode to H.264 even when probe says already
    playable — use if a file is corrupt or probes wrong.
    """
    if not path or not os.path.exists(path):
        return False

    dims = _probe_video_dimensions(path)
    if not dims:
        return False

    _width, height = dims
    codec = _probe_video_codec_name(path)
    need_scale = height > 720
    need_codec = not _codec_is_broadly_playable(codec)

    if not always_reencode and not need_scale and not need_codec:
        return False

    if always_reencode:
        need_codec = True

    ffmpeg = _which("ffmpeg")
    if not ffmpeg:
        return False

    directory = os.path.dirname(path)
    base = os.path.basename(path)
    name, ext = os.path.splitext(base)

    fd, tmp_path = tempfile.mkstemp(prefix=f"{name}_norm_", suffix=ext, dir=directory)
    os.close(fd)

    has_audio = _has_audio_stream(path)
    if has_audio:
        audio_args = ["-c:a", "aac", "-b:a", "128k"]
    else:
        audio_args = ["-an"]

    try:
        cmd = [ffmpeg, "-y", "-i", path]
        if need_scale:
            cmd.extend(["-vf", "scale=-2:720"])
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "23",
                "-pix_fmt",
                "yuv420p",
                *audio_args,
                "-movflags",
                "+faststart",
                tmp_path,
            ]
        )
        subprocess.run(
            cmd,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=900,
        )

        if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) < 256:
            logger.warning("normalize_reel_video_for_playback: output missing or too small for %s", path)
            raise RuntimeError("transcode output invalid")

        os.replace(tmp_path, path)
        ensure_media_file_world_readable(path)
        logger.info(
            "normalize_reel_video_for_playback: ok %s (codec_in=%s need_scale=%s need_codec=%s)",
            path,
            codec,
            need_scale,
            need_codec,
        )
        return True
    except Exception as e:
        extra = ""
        if isinstance(e, subprocess.CalledProcessError) and e.stdout:
            extra = (e.stdout[:800] or "").strip()
        logger.warning(
            "normalize_reel_video_for_playback failed for %s (codec=%s has_audio=%s): %s %s",
            path,
            codec,
            has_audio,
            e,
            extra,
        )
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass
        return False


def transcode_to_max_720p(path: str) -> bool:
    """Backward-compatible name; calls :func:`normalize_reel_video_for_playback`."""
    return normalize_reel_video_for_playback(path)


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

    # Avoid seeking past the end on very short clips (common for test uploads).
    dur = _probe_duration_seconds(video_path)
    if dur is not None and dur > 0:
        cap = max(dur - 0.05, 0.01)
        at_seconds = min(max(at_seconds, 0.01), cap)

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
                "-update",
                "1",
                output_path,
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=60,
        )
        # Success if the output file was written (ffmpeg sometimes exits non-zero despite writing the frame)
        return os.path.exists(output_path) and os.path.getsize(output_path) > 0
    except Exception:
        return False


