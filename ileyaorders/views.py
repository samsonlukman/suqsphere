from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import WaitlistEntrySerializer
from .models import LagosRamsLocationLead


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


@ensure_csrf_cookie
def lagos_rams_location(request):
    context = {
        "areas": [label for _, label in LagosRamsLocationLead.Area.choices],
        "success": False,
        "errors": {},
        "values": {"full_name": "", "phone_number": "", "area": ""},
    }
    if request.method == "POST":
        full_name = (request.POST.get("full_name") or "").strip()
        phone_number = (request.POST.get("phone_number") or "").strip()
        area = (request.POST.get("area") or "").strip()
        context["values"] = {
            "full_name": full_name,
            "phone_number": phone_number,
            "area": area,
        }

        errors: dict[str, str] = {}
        if len(full_name) < 2:
            errors["full_name"] = "Please enter your name."
        digits = "".join(c for c in phone_number if c.isdigit())
        if len(digits) < 10:
            errors["phone_number"] = "Please enter a valid phone number."
        valid_areas = {label for _, label in LagosRamsLocationLead.Area.choices}
        if area not in valid_areas:
            errors["area"] = "Please select your area in Lagos."

        if not errors:
            LagosRamsLocationLead.objects.create(
                full_name=full_name[:200],
                phone_number=phone_number[:32],
                area=area,
            )
            context["success"] = True
            context["values"] = {"full_name": "", "phone_number": "", "area": ""}
        else:
            context["errors"] = errors
    return render(request, "ileyaorders/lagos_rams_location.html", context)
