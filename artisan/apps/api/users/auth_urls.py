from django.urls import path

from users.views.auth import (
    AppleLoginStubView,
    GoogleLoginStubView,
    LoginView,
    LogoutView,
    OTPRequestView,
    OTPVerifyView,
    RefreshView,
    RegisterView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("otp/request/", OTPRequestView.as_view(), name="auth-otp-request"),
    path("otp/verify/", OTPVerifyView.as_view(), name="auth-otp-verify"),
    path("google/", GoogleLoginStubView.as_view(), name="auth-google-stub"),
    path("apple/", AppleLoginStubView.as_view(), name="auth-apple-stub"),
]
