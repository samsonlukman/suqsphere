from django.contrib.auth import authenticate, get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from users.bridge import get_or_create_artisan_account, serialize_profile
from users.serializers import (
    LoginSerializer,
    OTPRequestSerializer,
    OTPVerifySerializer,
    RegisterSerializer,
    SocialLoginStubSerializer,
)
from users.services.otp import OTPError, create_otp, normalize_phone, verify_otp

User = get_user_model()


def _resolve_user(email: str, password: str, request):
    email = email.lower()
    user = authenticate(request, username=email, password=password)
    if user is not None:
        return user
    try:
        user_obj = User.objects.get(email__iexact=email)
    except User.DoesNotExist:
        return None
    user = authenticate(request, username=user_obj.username, password=password)
    if user is not None:
        return user
    if user_obj.check_password(password) and not user_obj.is_active:
        if getattr(user_obj, "last_login", None):
            return "paused"
        return None
    return None


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        get_or_create_artisan_account(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "profile": serialize_profile(user, request),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = _resolve_user(
            serializer.validated_data["email"],
            serializer.validated_data["password"],
            request,
        )
        if result == "paused":
            return Response(
                {
                    "detail": "Your account is on a break. Use Reactivate account on the login screen to return.",
                    "errors": {"non_field_errors": ["account_paused"]},
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        if result is None:
            return Response(
                {"detail": "Invalid email or password.", "errors": {}},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        user = result
        refresh = RefreshToken.for_user(user)
        get_or_create_artisan_account(user)
        return Response(
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "profile": serialize_profile(user, request),
            }
        )


class RefreshView(TokenRefreshView):
    permission_classes = [AllowAny]
    serializer_class = TokenRefreshSerializer


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required.", "errors": {"refresh": ["This field is required."]}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
        except Exception:
            return Response(
                {"detail": "Invalid or expired refresh token.", "errors": {}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class OTPRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            phone = normalize_phone(serializer.validated_data["phone"])
        except ValueError as exc:
            return Response(
                {"detail": str(exc), "errors": {"phone": [str(exc)]}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        create_otp(phone)
        account = get_or_create_artisan_account(request.user)
        account.phone = phone
        if hasattr(request.user, "phone_number"):
            request.user.phone_number = phone
            request.user.save(update_fields=["phone_number"])
        account.phone_verified = False
        account.save(update_fields=["phone", "phone_verified", "updated_at"])

        return Response({"detail": "Verification code sent.", "phone": phone})


class OTPVerifyView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            phone = normalize_phone(serializer.validated_data["phone"])
            verify_otp(phone, serializer.validated_data["code"])
        except ValueError as exc:
            return Response(
                {"detail": str(exc), "errors": {"phone": [str(exc)]}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except OTPError as exc:
            errors = {}
            if exc.code == "invalid":
                errors = {"code": [str(exc)]}
            elif exc.code in {"expired", "max_attempts", "not_found"}:
                errors = {"non_field_errors": [str(exc)]}
            return Response(
                {"detail": str(exc), "errors": errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        account = get_or_create_artisan_account(request.user)
        stored_phone = getattr(request.user, "phone_number", None) or account.phone or ""
        if stored_phone != phone:
            return Response(
                {"detail": "Phone does not match your profile.", "errors": {"phone": ["Mismatch."]}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        account.phone_verified = True
        account.save(update_fields=["phone_verified", "updated_at"])
        return Response(
            {
                "detail": "Phone verified.",
                "profile": serialize_profile(request.user, request),
            }
        )


class GoogleLoginStubView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        from django.conf import settings

        if not settings.FEATURE_SOCIAL_LOGIN:
            return Response(
                {"detail": "Social login is disabled.", "errors": {}},
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )
        serializer = SocialLoginStubSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({"detail": "Not implemented."}, status=status.HTTP_501_NOT_IMPLEMENTED)


class AppleLoginStubView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        from django.conf import settings

        if not settings.FEATURE_SOCIAL_LOGIN:
            return Response(
                {"detail": "Social login is disabled.", "errors": {}},
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )
        serializer = SocialLoginStubSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({"detail": "Not implemented."}, status=status.HTTP_501_NOT_IMPLEMENTED)
