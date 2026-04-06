"""
User blocks, content reports, and moderation-related APIs (UGC policy).
"""
import logging
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from network.email_service import EmailService
from network.models import (
    ContentReport,
    Post,
    Product,
    Reel,
    Review,
    ServiceReview,
    User,
    UserBlock,
    UserHiddenContent,
)
from network.notifications.service import NotificationService

logger = logging.getLogger(__name__)

# Mobile app sends Authorization: Token; CSRF cookie is often missing in React Native.
# Exempt these API views from Django CSRF and authenticate via token (and session for web).
_MOD_AUTH = [TokenAuthentication, SessionAuthentication]


@method_decorator(csrf_exempt, name='dispatch')
class UserBlockView(APIView):
    """List blocks (GET) or block a user (POST)."""

    authentication_classes = _MOD_AUTH
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = (
            UserBlock.objects.filter(blocker=request.user)
            .select_related("blocked")
            .order_by("-created_at")
        )
        blocked_users = [
            {
                "id": b.blocked_id,
                "username": b.blocked.username,
                "blocked_at": b.created_at.isoformat(),
            }
            for b in qs
        ]
        ids = [u["id"] for u in blocked_users]
        return Response({"blocked_user_ids": ids, "blocked_users": blocked_users})

    def post(self, request):
        uid = request.data.get("user_id")
        reason = (request.data.get("reason") or "").strip()
        try:
            uid = int(uid)
        except (TypeError, ValueError):
            return Response({"error": "user_id is required"}, status=status.HTTP_400_BAD_REQUEST)
        if uid == request.user.id:
            return Response({"error": "You cannot block yourself"}, status=status.HTTP_400_BAD_REQUEST)
        target = get_object_or_404(User, pk=uid)
        UserBlock.objects.get_or_create(blocker=request.user, blocked=target)
        try:
            EmailService.send_user_block_notification(request.user, target, reason)
        except Exception:
            pass
        return Response({"status": "ok", "blocked_user_id": uid})


@method_decorator(csrf_exempt, name='dispatch')
class UserBlockDestroyView(APIView):
    authentication_classes = _MOD_AUTH
    permission_classes = [IsAuthenticated]

    def delete(self, request, user_id):
        UserBlock.objects.filter(blocker=request.user, blocked_id=user_id).delete()
        return Response({"status": "ok"})


@method_decorator(csrf_exempt, name='dispatch')
class ContentReportCreateView(APIView):
    authentication_classes = _MOD_AUTH
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        ct = (request.data.get("content_type") or "").strip()
        try:
            oid = int(request.data.get("object_id"))
        except (TypeError, ValueError):
            return Response({"error": "object_id is required"}, status=status.HTTP_400_BAD_REQUEST)
        category = (request.data.get("category") or "other").strip()
        description = (request.data.get("description") or "").strip()
        valid_cats = [c[0] for c in ContentReport.CATEGORY_CHOICES]
        if category not in valid_cats:
            category = "other"

        post = reel = product = product_review = service_review = None
        reported_user = None

        if ct == "post":
            post = get_object_or_404(Post, pk=oid)
            reported_user = post.user
        elif ct == "reel":
            reel = get_object_or_404(Reel, pk=oid)
            reported_user = reel.user
        elif ct == "product":
            product = get_object_or_404(Product, pk=oid)
            reported_user = product.seller
        elif ct == "product_review":
            product_review = get_object_or_404(Review, pk=oid)
            reported_user = product_review.author
        elif ct == "service_review":
            service_review = get_object_or_404(ServiceReview, pk=oid)
            reported_user = service_review.reviewer
        else:
            return Response(
                {"error": "content_type must be post, reel, product, product_review, or service_review"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if reported_user and reported_user.id == request.user.id:
            return Response({"error": "You cannot report your own content"}, status=status.HTTP_400_BAD_REQUEST)

        report = ContentReport.objects.create(
            reporter=request.user,
            reported_user=reported_user,
            category=category,
            description=description,
            post=post,
            reel=reel,
            product=product,
            product_review=product_review,
            service_review=service_review,
        )

        UserHiddenContent.objects.get_or_create(
            user=request.user,
            content_type=ct,
            object_id=oid,
            defaults={},
        )

        try:
            EmailService.send_content_report_notification(report)
        except Exception as exc:
            # Keep report submission successful even if SMTP fails, but log the reason for dev visibility.
            logger.warning("Failed to send content report email for report_id=%s: %s", report.id, exc)

        return Response(
            {
                "id": report.id,
                "status": report.status,
                "message": "Report received. This content is hidden from your feed while we review.",
            },
            status=status.HTTP_201_CREATED,
        )


@method_decorator(csrf_exempt, name='dispatch')
class ContentReportListView(APIView):
    """Reports filed by the current user (with resolution status)."""

    authentication_classes = _MOD_AUTH
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = ContentReport.objects.filter(reporter=request.user).order_by("-created_at")[:100]
        data = []
        for r in qs:
            data.append(
                {
                    "id": r.id,
                    "content_type": _report_content_type(r),
                    "object_id": _report_object_id(r),
                    "category": r.category,
                    "status": r.status,
                    "resolution_message": r.resolution_message,
                    "resolved_at": r.resolved_at.isoformat() if r.resolved_at else None,
                    "created_at": r.created_at.isoformat(),
                }
            )
        return Response({"results": data})


def _report_content_type(r: ContentReport):
    if r.post_id:
        return "post"
    if r.reel_id:
        return "reel"
    if r.product_id:
        return "product"
    if r.product_review_id:
        return "product_review"
    if r.service_review_id:
        return "service_review"
    return None


def _report_object_id(r: ContentReport):
    if r.post_id:
        return r.post_id
    if r.reel_id:
        return r.reel_id
    if r.product_id:
        return r.product_id
    if r.product_review_id:
        return r.product_review_id
    if r.service_review_id:
        return r.service_review_id
    return None


def notify_report_resolution(report: ContentReport):
    """Called from admin when status changes."""
    if not report.resolution_message:
        return
    try:
        NotificationService.create(
            recipient=report.reporter,
            sender=None,
            notification_type="system",
            message="Content report update: " + report.resolution_message[:500],
            metadata={"content_report_id": report.id, "status": report.status},
        )
    except Exception:
        pass
    try:
        if report.reporter.email:
            EmailService.send_report_resolution_email(report)
    except Exception:
        pass
