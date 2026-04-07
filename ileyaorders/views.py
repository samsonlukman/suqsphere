from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import WaitlistEntrySerializer


@ensure_csrf_cookie
def ileya2026_landing(request):
    """Public landing page for Ileya 2026 waitlist."""
    return render(request, "ileyaorders/landing.html")


class WaitlistCreateAPIView(APIView):
    """POST /api/waitlist/ — create a waitlist entry (no auth)."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, *args, **kwargs):
        ser = WaitlistEntrySerializer(data=request.data)
        if ser.is_valid():
            ser.save()
            return Response(
                {"ok": True, "message": "Waitlist joined successfully."},
                status=status.HTTP_201_CREATED,
            )
        return Response(ser.errors, status=status.HTTP_400_BAD_REQUEST)
