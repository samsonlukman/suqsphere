from django.shortcuts import render
import re
from django.views.decorators.csrf import ensure_csrf_cookie
from django.http import HttpResponseRedirect
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Ileya26AccessCode, Ileya26DevRegistration, LagosRamsLocationLead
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


ILEYA26_SESSION_CODE = "ileya26_dev_code"


def _normalize_ileya26_code(raw: str) -> str | None:
    s = (raw or "").strip().upper().replace(" ", "")
    m = re.match(r"^SUQ-?(\d{7})$", s)
    if not m:
        return None
    return f"SUQ-{m.group(1)}"


@ensure_csrf_cookie
def ileya26_dev(request):
    """Public Ileya26 dev flow: verify SUQ code, then register or update details."""
    locations = [label for _, label in Ileya26DevRegistration.Location.choices]
    valid_location_values = {v for v, _ in Ileya26DevRegistration.Location.choices}

    session_code = request.session.get(ILEYA26_SESSION_CODE)

    def ctx_form(reg=None):
        sid = request.session.get(ILEYA26_SESSION_CODE) or ""
        if reg:
            values = {
                "full_name": reg.full_name or "",
                "location": reg.location or "",
                "orders": reg.orders or "",
                "livestock_tags": reg.livestock_tags or "",
                "phone_number": reg.phone_number or "",
            }
        else:
            values = {
                "full_name": "",
                "location": "",
                "orders": "",
                "livestock_tags": "",
                "phone_number": "",
            }
        return {
            "step": "form",
            "locations": locations,
            "errors": {},
            "values": values,
            "verified_code": sid,
        }

    if request.method == "POST" and request.POST.get("action") == "clear_code":
        request.session.pop(ILEYA26_SESSION_CODE, None)
        return HttpResponseRedirect(request.path)

    if request.method == "POST" and request.POST.get("action") == "verify_code":
        normalized = _normalize_ileya26_code(request.POST.get("code", ""))
        errors = {}
        if not normalized:
            errors["code"] = "Enter a valid code like SUQ-1234567."
        elif not Ileya26AccessCode.objects.filter(code=normalized).exists():
            errors["code"] = "That code is not recognized."
        if errors:
            return render(
                request,
                "ileyaorders/ileya26_dev.html",
                {"step": "code", "errors": errors, "code_value": (request.POST.get("code") or "").strip()},
            )
        request.session[ILEYA26_SESSION_CODE] = normalized
        request.session.modified = True
        code_obj = Ileya26AccessCode.objects.get(code=normalized)
        reg = Ileya26DevRegistration.objects.filter(access_code=code_obj).first()
        return render(
            request,
            "ileyaorders/ileya26_dev.html",
            {**ctx_form(reg), "success": False},
        )

    if request.method == "POST" and request.POST.get("action") == "save_registration":
        if not session_code:
            return HttpResponseRedirect(request.path)
        code_obj = Ileya26AccessCode.objects.filter(code=session_code).first()
        if not code_obj:
            request.session.pop(ILEYA26_SESSION_CODE, None)
            return HttpResponseRedirect(request.path)

        full_name = (request.POST.get("full_name") or "").strip()
        location = (request.POST.get("location") or "").strip()
        orders = (request.POST.get("orders") or "").strip()
        livestock_tags = (request.POST.get("livestock_tags") or "").strip()
        phone_number = (request.POST.get("phone_number") or "").strip()

        errors: dict[str, str] = {}
        if len(full_name) < 2:
            errors["full_name"] = "Please enter your name."
        if location not in valid_location_values:
            errors["location"] = "Please select a location."
        digits = "".join(c for c in phone_number if c.isdigit())
        if len(digits) < 10:
            errors["phone_number"] = "Please enter a valid phone number."

        if errors:
            existing = Ileya26DevRegistration.objects.filter(access_code=code_obj).first()
            return render(
                request,
                "ileyaorders/ileya26_dev.html",
                {
                    **ctx_form(existing),
                    "errors": errors,
                    "values": {
                        "full_name": full_name,
                        "location": location,
                        "orders": orders,
                        "livestock_tags": livestock_tags,
                        "phone_number": phone_number,
                    },
                },
            )

        reg = Ileya26DevRegistration.objects.filter(access_code=code_obj).first()
        if reg is None:
            Ileya26DevRegistration.objects.create(
                access_code=code_obj,
                full_name=full_name[:200],
                location=location,
                orders=orders,
                livestock_tags=livestock_tags,
                phone_number=phone_number[:32],
            )
            code_obj.claimed_at = timezone.now()
            code_obj.save(update_fields=["claimed_at"])
        else:
            reg.full_name = full_name[:200]
            reg.location = location
            reg.orders = orders
            reg.livestock_tags = livestock_tags
            reg.phone_number = phone_number[:32]
            reg.save()

        reg = Ileya26DevRegistration.objects.get(access_code=code_obj)
        return render(
            request,
            "ileyaorders/ileya26_dev.html",
            {
                **ctx_form(reg),
                "success": True,
            },
        )

    if session_code:
        code_obj = Ileya26AccessCode.objects.filter(code=session_code).first()
        if not code_obj:
            request.session.pop(ILEYA26_SESSION_CODE, None)
            return render(request, "ileyaorders/ileya26_dev.html", {"step": "code", "errors": {}, "code_value": ""})
        reg = Ileya26DevRegistration.objects.filter(access_code=code_obj).first()
        return render(request, "ileyaorders/ileya26_dev.html", {**ctx_form(reg), "success": False})

    return render(request, "ileyaorders/ileya26_dev.html", {"step": "code", "errors": {}, "code_value": ""})
