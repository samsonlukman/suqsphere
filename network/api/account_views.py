"""
Account lifecycle: data export, pause (take a break), resume, permanent deletion.
"""
import csv
import io
import json
import zipfile
from django.conf import settings
from django.core.cache import cache
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.http import HttpResponse
from django.contrib.auth import get_user_model, login, logout
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.authtoken.models import Token

from network.models import Comment, DeviceToken, Post, Reel, ReelComment
from network.api.serializers import UserSerializer
from network.embedly_operator import augment_user_api_dict
from network.utils.export_tokens import (
    EXPORT_TTL_SECONDS,
    mint_export_download_token,
    resolve_export_download_token,
)

User = get_user_model()

EXPORT_RATE_CACHE_PREFIX = "acct_export_rate:"
EXPORT_MAX_PER_DAY = 3


def _export_rate_ok(user_id: int) -> bool:
    key = f"{EXPORT_RATE_CACHE_PREFIX}{user_id}"
    count = cache.get(key, 0)
    return count < EXPORT_MAX_PER_DAY


def _record_export(user_id: int) -> None:
    key = f"{EXPORT_RATE_CACHE_PREFIX}{user_id}"
    count = cache.get(key, 0)
    cache.set(key, count + 1, 60 * 60 * 24)


def _verify_export_password(user, password: str) -> bool:
    if not password:
        return False
    return user.check_password(password)


def _browser_origin_allowed(request) -> bool:
    """Block cross-origin browser export requests (CORS bypass via form posts)."""
    origin = (request.META.get("HTTP_ORIGIN") or "").strip()
    if not origin:
        return True
    allowed = getattr(settings, "CORS_ALLOWED_ORIGINS", [])
    normalized = {o.rstrip("/") for o in allowed}
    return origin.rstrip("/") in normalized


class AccountExportZipBrowserTokenView(APIView):
    """Mint a short-lived opaque token for browser ZIP download (requires password re-check)."""

    permission_classes = [IsAuthenticated]
    throttle_scope = "account_export"

    def post(self, request):
        if not _browser_origin_allowed(request):
            return Response(
                {"detail": "Export not allowed from this origin."},
                status=status.HTTP_403_FORBIDDEN,
            )
        password = (request.data.get("password") or "").strip()
        if not _verify_export_password(request.user, password):
            return Response(
                {"detail": "Password confirmation required."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not _export_rate_ok(request.user.pk):
            return Response(
                {"detail": "Export limit reached. Try again tomorrow."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        token = mint_export_download_token(request.user, request)
        _record_export(request.user.pk)
        return Response(
            {
                "token": token,
                "expires_in_seconds": EXPORT_TTL_SECONDS,
            }
        )


class AccountDataExportView(APIView):
    """JSON export of the user's posts, comments, and reels (requires password re-check)."""

    permission_classes = [IsAuthenticated]
    throttle_scope = "account_export"

    def get(self, request):
        return Response(
            {"detail": "Use POST with your account password to export data."},
            status=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def post(self, request):
        if not _browser_origin_allowed(request):
            return Response(
                {"detail": "Export not allowed from this origin."},
                status=status.HTTP_403_FORBIDDEN,
            )
        password = (request.data.get("password") or "").strip()
        if not _verify_export_password(request.user, password):
            return Response(
                {"detail": "Password confirmation required."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not _export_rate_ok(request.user.pk):
            return Response(
                {"detail": "Export limit reached. Try again tomorrow."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        _record_export(request.user.pk)
        return Response(self._build_payload(request.user))

    @staticmethod
    def _build_payload(user):
        posts = []
        for p in Post.objects.filter(user=user).order_by("-timestamp"):
            posts.append(
                {
                    "id": p.id,
                    "content": p.postContent,
                    "timestamp": p.timestamp.isoformat(),
                    "pinned": p.pinned,
                }
            )
        comments = []
        for c in Comment.objects.filter(author=user).order_by("-timestamp"):
            comments.append(
                {
                    "id": c.id,
                    "post_id": c.post_id,
                    "message": c.message,
                    "timestamp": c.timestamp.isoformat(),
                }
            )
        reels = []
        for r in Reel.objects.filter(user=user).order_by("-timestamp"):
            reels.append(
                {
                    "id": r.id,
                    "caption": r.caption,
                    "timestamp": r.timestamp.isoformat(),
                    "duration": r.duration,
                }
            )
        reel_comments = []
        for rc in ReelComment.objects.filter(author=user).order_by("-timestamp"):
            reel_comments.append(
                {
                    "id": rc.id,
                    "reel_id": rc.reel_id,
                    "message": rc.message,
                    "timestamp": rc.timestamp.isoformat(),
                }
            )
        return {
            "export_version": 1,
            "exported_at": timezone.now().isoformat(),
            "profile": {
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "date_joined": user.date_joined.isoformat() if user.date_joined else None,
            },
            "posts": posts,
            "comments_on_posts": comments,
            "reels": reels,
            "comments_on_reels": reel_comments,
        }


class AccountDataExportZipView(APIView):
    """
    ZIP export of the user's account data.

    Includes:
    - export.json (structured, complete)
    - posts.csv, comments_on_posts.csv, reels.csv, comments_on_reels.csv (Excel-friendly)
    - media/ (when server can access file paths)
    - media_manifest.json (always, includes file paths and/or URLs)
    """

    permission_classes = [AllowAny]
    throttle_scope = "account_export"

    def get(self, request):
        raw = request.GET.get("t") or request.GET.get("token")
        if raw:
            user = resolve_export_download_token(raw, request)
        if user is None:
                return HttpResponse("Unauthorized", status=401, content_type="text/plain")
        elif getattr(request.user, "is_authenticated", False):
            password = (request.GET.get("password") or "").strip()
            if not _verify_export_password(request.user, password):
                return HttpResponse("Unauthorized", status=401, content_type="text/plain")
            if not _export_rate_ok(request.user.pk):
                return HttpResponse("Too many requests", status=429, content_type="text/plain")
            user = request.user
            _record_export(user.pk)
        else:
            return HttpResponse("Unauthorized", status=401, content_type="text/plain")

        # Build the same structured payload as JSON export.
        posts_qs = Post.objects.filter(user=user).order_by("-timestamp").prefetch_related("post_images")
        comments_qs = Comment.objects.filter(author=user).order_by("-timestamp")
        reels_qs = Reel.objects.filter(user=user).order_by("-timestamp")
        reel_comments_qs = ReelComment.objects.filter(author=user).order_by("-timestamp")

        posts = []
        media_manifest = {"images": [], "videos": [], "thumbnails": []}

        for p in posts_qs:
            img_entries = []
            for pi in getattr(p, "post_images", []).all():
                if not getattr(pi, "post_image", None):
                    continue
                f = pi.post_image
                img_entries.append(
                    {
                        "post_image_name": getattr(f, "name", None),
                        "url": getattr(f, "url", None) if hasattr(f, "url") else None,
                    }
                )
                media_manifest["images"].append(
                    {
                        "type": "post_image",
                        "post_id": p.id,
                        "storage_name": getattr(f, "name", None),
                        "url": getattr(f, "url", None) if hasattr(f, "url") else None,
                    }
                )
            posts.append(
                {
                    "id": p.id,
                    "content": p.postContent,
                    "timestamp": p.timestamp.isoformat(),
                    "pinned": p.pinned,
                    "images": img_entries,
                }
            )

        comments = [
            {
                "id": c.id,
                "post_id": c.post_id,
                "message": c.message,
                "timestamp": c.timestamp.isoformat(),
            }
            for c in comments_qs
        ]

        reels = []
        for r in reels_qs:
            video = getattr(r, "video", None)
            thumb = getattr(r, "thumbnail", None)
            reels.append(
                {
                    "id": r.id,
                    "caption": r.caption,
                    "timestamp": r.timestamp.isoformat(),
                    "duration": r.duration,
                    "video": {
                        "storage_name": getattr(video, "name", None) if video else None,
                        "url": getattr(video, "url", None) if video and hasattr(video, "url") else None,
                    },
                    "thumbnail": {
                        "storage_name": getattr(thumb, "name", None) if thumb else None,
                        "url": getattr(thumb, "url", None) if thumb and hasattr(thumb, "url") else None,
                    },
                }
            )
            if video:
                media_manifest["videos"].append(
                    {
                        "type": "reel_video",
                        "reel_id": r.id,
                        "storage_name": getattr(video, "name", None),
                        "url": getattr(video, "url", None) if hasattr(video, "url") else None,
                    }
                )
            if thumb:
                media_manifest["thumbnails"].append(
                    {
                        "type": "reel_thumbnail",
                        "reel_id": r.id,
                        "storage_name": getattr(thumb, "name", None),
                        "url": getattr(thumb, "url", None) if hasattr(thumb, "url") else None,
                    }
                )

        reel_comments = [
            {
                "id": rc.id,
                "reel_id": rc.reel_id,
                "message": rc.message,
                "timestamp": rc.timestamp.isoformat(),
            }
            for rc in reel_comments_qs
        ]

        payload = {
            "export_version": 2,
            "exported_at": timezone.now().isoformat(),
            "profile": {
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "date_joined": user.date_joined.isoformat() if user.date_joined else None,
            },
            "posts": posts,
            "comments_on_posts": comments,
            "reels": reels,
            "comments_on_reels": reel_comments,
        }

        zip_buf = io.BytesIO()
        with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            # JSON (complete export)
            zf.writestr("export.json", json.dumps(payload, ensure_ascii=False, indent=2))

            # CSV helpers
            def write_csv(path, fieldnames, rows):
                out = io.StringIO()
                w = csv.DictWriter(out, fieldnames=fieldnames, extrasaction="ignore")
                w.writeheader()
                for row in rows:
                    w.writerow(row)
                zf.writestr(path, out.getvalue())

            write_csv(
                "posts.csv",
                ["id", "content", "timestamp", "pinned"],
                [{"id": p["id"], "content": p["content"], "timestamp": p["timestamp"], "pinned": p["pinned"]} for p in posts],
            )
            write_csv(
                "comments_on_posts.csv",
                ["id", "post_id", "message", "timestamp"],
                comments,
            )
            write_csv(
                "reels.csv",
                ["id", "caption", "timestamp", "duration", "video_url", "thumbnail_url"],
                [
                    {
                        "id": r["id"],
                        "caption": r["caption"],
                        "timestamp": r["timestamp"],
                        "duration": r["duration"],
                        "video_url": (r.get("video") or {}).get("url"),
                        "thumbnail_url": (r.get("thumbnail") or {}).get("url"),
                    }
                    for r in reels
                ],
            )
            write_csv(
                "comments_on_reels.csv",
                ["id", "reel_id", "message", "timestamp"],
                reel_comments,
            )

            # Media inclusion (best-effort): include file bytes only when storage is local/accessible.
            def try_add_file(storage_name, dest_prefix):
                if not storage_name:
                    return None
                try:
                    # storage_name is relative to MEDIA_ROOT for default FileSystemStorage.
                    abs_path = None
                    if getattr(settings, "MEDIA_ROOT", None):
                        abs_path = settings.MEDIA_ROOT.rstrip("/") + "/" + storage_name.lstrip("/")
                    if abs_path and isinstance(abs_path, str):
                        with open(abs_path, "rb") as f:
                            data = f.read()
                        # Put it under media/ with a deterministic name.
                        leaf = storage_name.split("/")[-1]
                        arcname = f"media/{dest_prefix}/{leaf}"
                        zf.writestr(arcname, data)
                        return arcname
                except Exception:
                    return None
                return None

            for img in media_manifest["images"]:
                img["zip_path"] = try_add_file(img.get("storage_name"), "images")
            for vid in media_manifest["videos"]:
                vid["zip_path"] = try_add_file(vid.get("storage_name"), "videos")
            for th in media_manifest["thumbnails"]:
                th["zip_path"] = try_add_file(th.get("storage_name"), "thumbnails")

            zf.writestr("media_manifest.json", json.dumps(media_manifest, ensure_ascii=False, indent=2))

        zip_bytes = zip_buf.getvalue()
        filename = f"suqsphere-export-{user.username}-{timezone.now().strftime('%Y%m%d-%H%M%S')}.zip"
        resp = HttpResponse(zip_bytes, content_type="application/zip")
        resp["Content-Disposition"] = f'attachment; filename="{filename}"'
        resp["Content-Length"] = str(len(zip_bytes))
        return resp


class AccountPauseView(APIView):
    """Temporarily disable the account (take a break). User cannot sign in until they resume."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        user.is_active = False
        user.save(update_fields=["is_active"])
        Token.objects.filter(user=user).delete()
        DeviceToken.objects.filter(user=user).delete()
        logout(request)
        return Response(
            {"detail": "Your account is on a break. Sign in again and choose Reactivate account to return."},
            status=status.HTTP_200_OK,
        )


class AccountResumeView(APIView):
    """Re-enable a paused account (username/email + password; rate-limited)."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "account_resume"

    def post(self, request):
        data = request.data or {}
        login_value = (data.get("username") or "").strip()
        password = data.get("password") or ""
        if not login_value or not password:
            return Response(
                {"detail": "Username (or email) and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user_obj = None
        if "@" in login_value:
            user_obj = User.objects.filter(email__iexact=login_value).first()
        if user_obj is None:
            user_obj = User.objects.filter(username__iexact=login_value).first()
        if user_obj is None:
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not user_obj.check_password(password):
            return Response(
                {"detail": "Invalid credentials."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user_obj.is_active:
            return Response(
                {"detail": "This account is already active. Sign in normally."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user_obj.is_active = True
        user_obj.save(update_fields=["is_active"])
        token, _ = Token.objects.get_or_create(user=user_obj)
        login(request, user_obj)
        user_serializer = UserSerializer(user_obj, context={"request": request})
        return Response(
            {
                "token": token.key,
                "user_data": augment_user_api_dict(user_serializer.data, user_obj),
            },
            status=status.HTTP_200_OK,
        )


class AccountPermanentDeleteView(APIView):
    """Permanently delete the authenticated account and associated data (password + typed confirmation)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.is_superuser:
            return Response(
                {"detail": "Superuser accounts cannot be deleted through the app."},
                status=status.HTTP_403_FORBIDDEN,
            )
        data = request.data or {}
        password = data.get("password") or ""
        confirmation = (data.get("confirmation") or "").strip()
        if confirmation != "DELETE":
            return Response(
                {"detail": 'Type DELETE in the confirmation field to permanently delete your account.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not user.check_password(password):
            return Response(
                {"detail": "Incorrect password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        uid = user.pk
        with transaction.atomic():
            Token.objects.filter(user_id=uid).delete()
            DeviceToken.objects.filter(user_id=uid).delete()
            logout(request)
            user.delete()
        return Response(
            {"detail": "Your account has been permanently deleted."},
            status=status.HTTP_200_OK,
        )
