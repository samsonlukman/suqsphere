"""
Two-step Django admin login: password, then email OTP to the staff user's email.

Uses a DB row (AdminLoginChallenge) so OTP works with multiple workers/processes.
"""

from __future__ import annotations

import re

from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth import REDIRECT_FIELD_NAME, login
from django.core.mail import send_mail
from django.http import HttpResponseRedirect
from django.shortcuts import resolve_url
from django.utils.decorators import method_decorator
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters
from django.views.generic import FormView

from network.models import AdminLoginChallenge


def _admin_otp_digits() -> int:
    try:
        n = int(getattr(settings, "ADMIN_LOGIN_OTP_DIGITS", 6))
    except (TypeError, ValueError):
        n = 6
    return max(4, min(10, n))


def _admin_otp_ttl_seconds() -> int:
    try:
        n = int(getattr(settings, "ADMIN_LOGIN_OTP_TTL_SECONDS", 600))
    except (TypeError, ValueError):
        n = 600
    return max(60, min(3600, n))


def _admin_otp_resend_seconds() -> int:
    try:
        n = int(getattr(settings, "ADMIN_LOGIN_OTP_RESEND_SECONDS", 45))
    except (TypeError, ValueError):
        n = 45
    return max(15, min(600, n))


def _mask_email(email: str) -> str:
    e = (email or "").strip()
    if "@" not in e:
        return "your email"
    local, _, domain = e.partition("@")
    if len(local) <= 2:
        masked_local = local[0] + "***" if local else "***"
    else:
        masked_local = f"{local[0]}***{local[-1]}"
    return f"{masked_local}@{domain}"


def _send_admin_otp_email(*, to_email: str, code: str) -> None:
    subject = "SuqSphere admin login code"
    body = (
        "Use this one-time code to finish signing in to Django admin:\n\n"
        f"{code}\n\n"
        "If you did not attempt to log in, ignore this email and consider rotating your password.\n"
    )
    send_mail(
        subject,
        body,
        settings.DEFAULT_FROM_EMAIL,
        [to_email],
        fail_silently=False,
    )


class AdminOtpVerifyForm(forms.Form):
    otp = forms.CharField(
        label="One-time code",
        max_length=16,
        widget=forms.TextInput(
            attrs={
                "autocomplete": "one-time-code",
                "inputmode": "numeric",
                "autofocus": True,
            }
        ),
    )


@method_decorator(sensitive_post_parameters("password", "username", "otp"), name="dispatch")
@method_decorator(csrf_protect, name="dispatch")
@method_decorator(never_cache, name="dispatch")
class AdminLoginView(FormView):
    template_name = "admin/login.html"
    form_class = AdminAuthenticationForm

    def get_success_url_allowed_hosts(self):
        """Same idea as Django's redirect host check (compat across Django versions)."""
        hosts = {h for h in (getattr(settings, "ALLOWED_HOSTS", None) or []) if h}
        host = self.request.get_host()
        if host:
            hosts.add(host)
        return hosts

    def dispatch(self, request, *args, **kwargs):
        self.extra_context = getattr(self, "extra_context", None) or {}
        return super().dispatch(request, *args, **kwargs)

    def get_form_class(self):
        if self.request.session.get("admin_login_otp_step"):
            return AdminOtpVerifyForm
        return AdminAuthenticationForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if not self.request.session.get("admin_login_otp_step"):
            kwargs["request"] = self.request
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update(self.extra_context or {})
        ctx["title"] = "Log in"
        ctx["app_path"] = self.request.get_full_path()
        ctx["username"] = self.request.user.get_username()
        ctx["otp_step"] = bool(self.request.session.get("admin_login_otp_step"))
        ctx["masked_email"] = self.request.session.get("admin_login_masked_email", "")
        ctx["next"] = self.get_redirect_url() or ""
        return ctx

    def get_redirect_url(self):
        redirect_to = self.request.POST.get(REDIRECT_FIELD_NAME, self.request.GET.get(REDIRECT_FIELD_NAME, ""))
        url_is_safe = url_has_allowed_host_and_scheme(
            url=redirect_to,
            allowed_hosts=self.get_success_url_allowed_hosts(),
            require_https=self.request.is_secure(),
        )
        return redirect_to if url_is_safe else ""

    def form_valid(self, form):
        if self.request.session.get("admin_login_otp_step"):
            return self._handle_otp(form)
        return self._handle_password(form)

    def _handle_password(self, form: AdminAuthenticationForm):
        user = form.get_user()
        email = (getattr(user, "email", None) or "").strip()
        if not email:
            form.add_error(None, "This staff account has no email address; add one before using admin login.")
            return self.form_invalid(form)

        digits = _admin_otp_digits()
        ttl = _admin_otp_ttl_seconds()
        _challenge, code = AdminLoginChallenge.issue_for_user(user, digits=digits, ttl_seconds=ttl)

        try:
            _send_admin_otp_email(to_email=email, code=code)
        except Exception:
            AdminLoginChallenge.objects.filter(pk=_challenge.pk).delete()
            form.add_error(None, "Could not send the login code email. Try again in a moment.")
            return self.form_invalid(form)

        self.request.session["admin_login_otp_step"] = True
        self.request.session["admin_login_pending_user_id"] = user.pk
        self.request.session["admin_login_masked_email"] = _mask_email(email)
        messages.info(self.request, f"A login code was sent to {_mask_email(email)}.")
        return HttpResponseRedirect(self.request.get_full_path())

    def _handle_otp(self, form: AdminOtpVerifyForm):
        uid = self.request.session.get("admin_login_pending_user_id")
        if not uid:
            self._clear_pending()
            form.add_error(None, "Your login session expired. Please start again.")
            return self.form_invalid(form)

        try:
            challenge = AdminLoginChallenge.objects.select_related("user").get(user_id=uid)
        except AdminLoginChallenge.DoesNotExist:
            self._clear_pending()
            form.add_error(None, "Your login session expired. Please start again.")
            return self.form_invalid(form)

        if challenge.is_expired():
            challenge.delete()
            self._clear_pending()
            form.add_error(None, "That code has expired. Please log in again.")
            return self.form_invalid(form)

        otp = (form.cleaned_data.get("otp") or "").strip()
        if not re.fullmatch(r"\d+", otp or ""):
            form.add_error("otp", "Enter the numeric code from your email.")
            return self.form_invalid(form)

        if not challenge.verify_code(otp):
            form.add_error("otp", "Invalid code.")
            return self.form_invalid(form)

        user = challenge.user
        challenge.delete()
        self._clear_pending()

        backend = (getattr(settings, "AUTHENTICATION_BACKENDS", None) or ["django.contrib.auth.backends.ModelBackend"])[0]
        login(self.request, user, backend=backend)
        self.request.session.cycle_key()

        redirect_to = self.get_redirect_url()
        return HttpResponseRedirect(redirect_to or resolve_url("admin:index"))

    def _clear_pending(self):
        self.request.session.pop("admin_login_otp_step", None)
        self.request.session.pop("admin_login_pending_user_id", None)
        self.request.session.pop("admin_login_masked_email", None)

    def post(self, request, *args, **kwargs):
        if request.session.get("admin_login_otp_step") and request.POST.get("admin_resend_otp") == "1":
            return self._resend_otp()
        return super().post(request, *args, **kwargs)

    def _resend_otp(self):
        uid = self.request.session.get("admin_login_pending_user_id")
        if not uid:
            messages.error(self.request, "Your login session expired. Please start again.")
            return HttpResponseRedirect(self.request.path)

        from django.contrib.auth import get_user_model

        User = get_user_model()
        try:
            user = User.objects.get(pk=uid, is_active=True, is_staff=True)
        except User.DoesNotExist:
            self._clear_pending()
            messages.error(self.request, "Your login session expired. Please start again.")
            return HttpResponseRedirect(self.request.path)

        email = (getattr(user, "email", None) or "").strip()
        if not email:
            self._clear_pending()
            messages.error(self.request, "This staff account has no email address.")
            return HttpResponseRedirect(self.request.path)

        existing = getattr(user, "admin_login_challenge", None)
        if existing and not existing.is_expired() and existing.last_sent_at:
            from django.utils import timezone

            delta = timezone.now() - existing.last_sent_at
            cooldown = _admin_otp_resend_seconds()
            if delta.total_seconds() < cooldown:
                wait = int(cooldown - delta.total_seconds())
                messages.warning(self.request, f"Please wait {wait}s before requesting another code.")
                return HttpResponseRedirect(self.request.path)

        digits = _admin_otp_digits()
        ttl = _admin_otp_ttl_seconds()
        challenge, code = AdminLoginChallenge.issue_for_user(user, digits=digits, ttl_seconds=ttl)
        try:
            _send_admin_otp_email(to_email=email, code=code)
        except Exception:
            challenge.delete()
            messages.error(self.request, "Could not resend the code. Try again shortly.")
            return HttpResponseRedirect(self.request.path)

        messages.info(self.request, "A new login code was sent.")
        return HttpResponseRedirect(self.request.path)


admin_login = AdminLoginView.as_view()
