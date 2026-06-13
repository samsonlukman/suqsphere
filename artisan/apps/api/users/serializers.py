from django.contrib.auth import get_user_model
from rest_framework import serializers

from users.bridge import serialize_profile, split_full_name, update_profile
from users.models import ArtisanAccount, LocalFCMToken

User = get_user_model()


class ProfileSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    email = serializers.EmailField(read_only=True)
    username = serializers.CharField(read_only=True)
    full_name = serializers.CharField(required=False)
    user_type = serializers.ChoiceField(choices=ArtisanAccount.UserType.choices, required=False)
    phone = serializers.CharField(required=False, allow_blank=True)
    phone_verified = serializers.BooleanField(read_only=True)
    avatar = serializers.ImageField(required=False, allow_null=True)
    state = serializers.CharField(required=False, allow_blank=True)
    city = serializers.CharField(required=False, allow_blank=True)
    area = serializers.CharField(required=False, allow_blank=True)
    lat = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    lng = serializers.DecimalField(max_digits=9, decimal_places=6, required=False, allow_null=True)
    verified = serializers.BooleanField(read_only=True)
    country = serializers.CharField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    def to_representation(self, instance):
        return serialize_profile(instance, self.context.get("request"))

    def update(self, instance, validated_data):
        return update_profile(instance, validated_data, self.context.get("request"))


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    full_name = serializers.CharField(max_length=255)
    user_type = serializers.ChoiceField(choices=ArtisanAccount.UserType.choices)

    def validate_email(self, value: str) -> str:
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value.lower()

    def create(self, validated_data):
        first_name, last_name = split_full_name(validated_data["full_name"])
        email = validated_data["email"]
        user = User.objects.create_user(
            username=email,
            email=email,
            password=validated_data["password"],
            first_name=first_name,
            last_name=last_name,
            is_active=True,
        )
        if hasattr(user, "phone_number"):
            user.phone_number = ""
            user.save(update_fields=["phone_number"])
        ArtisanAccount.objects.create(
            user=user,
            user_type=validated_data["user_type"],
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class OTPRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)


class OTPVerifySerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    code = serializers.CharField(min_length=6, max_length=6)


class FCMTokenSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=512)
    platform = serializers.ChoiceField(choices=LocalFCMToken.Platform.choices)


class FCMTokenDeleteSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=512)


class SocialLoginStubSerializer(serializers.Serializer):
    id_token = serializers.CharField()

    def validate(self, attrs):
        raise serializers.ValidationError(
            "Social login is not enabled. Set FEATURE_SOCIAL_LOGIN when configured."
        )
