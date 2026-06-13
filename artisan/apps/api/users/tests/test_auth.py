import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user_payload():
    return {
        "email": "ada@example.com",
        "password": "securepass123",
        "full_name": "Ada Lovelace",
        "user_type": "client",
    }


@pytest.fixture
def fixed_otp(monkeypatch):
    monkeypatch.setattr("users.services.otp.generate_otp_code", lambda: "123456")


@pytest.mark.django_db
class TestAuthHappyPath:
    def test_register_login_me_otp_flow(self, api_client, user_payload, fixed_otp):
        register = api_client.post("/api/auth/register/", user_payload, format="json")
        assert register.status_code == 201
        assert "access" in register.data
        assert register.data["profile"]["full_name"] == "Ada Lovelace"
        assert register.data["profile"]["phone_verified"] is False

        login = api_client.post(
            "/api/auth/login/",
            {"email": user_payload["email"], "password": user_payload["password"]},
            format="json",
        )
        assert login.status_code == 200
        access = login.data["access"]
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        me = api_client.get("/api/me/")
        assert me.status_code == 200
        assert me.data["email"] == user_payload["email"]
        assert me.data["user_type"] == "client"

        otp_request = api_client.post(
            "/api/auth/otp/request/",
            {"phone": "08031234567"},
            format="json",
        )
        assert otp_request.status_code == 200
        assert otp_request.data["phone"] == "+2348031234567"

        otp_verify = api_client.post(
            "/api/auth/otp/verify/",
            {"phone": "08031234567", "code": "123456"},
            format="json",
        )
        assert otp_verify.status_code == 200
        assert otp_verify.data["profile"]["phone_verified"] is True
        assert otp_verify.data["profile"]["phone"] == "+2348031234567"


@pytest.mark.django_db
class TestAuthErrors:
    def test_register_duplicate_email(self, api_client, user_payload):
        api_client.post("/api/auth/register/", user_payload, format="json")
        duplicate = api_client.post("/api/auth/register/", user_payload, format="json")
        assert duplicate.status_code == 400
        assert "email" in duplicate.data["errors"]

    def test_login_invalid_password(self, api_client, user_payload):
        api_client.post("/api/auth/register/", user_payload, format="json")
        response = api_client.post(
            "/api/auth/login/",
            {"email": user_payload["email"], "password": "wrong-password"},
            format="json",
        )
        assert response.status_code == 401
        assert response.data["detail"] == "Invalid email or password."

    def test_otp_verify_wrong_code(self, api_client, user_payload, fixed_otp):
        register = api_client.post("/api/auth/register/", user_payload, format="json")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {register.data['access']}")
        api_client.post("/api/auth/otp/request/", {"phone": "08031234567"}, format="json")

        response = api_client.post(
            "/api/auth/otp/verify/",
            {"phone": "08031234567", "code": "000000"},
            format="json",
        )
        assert response.status_code == 400
        assert "code" in response.data["errors"]

    def test_otp_verify_max_attempts(self, api_client, user_payload, fixed_otp):
        register = api_client.post("/api/auth/register/", user_payload, format="json")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {register.data['access']}")
        api_client.post("/api/auth/otp/request/", {"phone": "08031234567"}, format="json")

        for _ in range(5):
            api_client.post(
                "/api/auth/otp/verify/",
                {"phone": "08031234567", "code": "000000"},
                format="json",
            )

        response = api_client.post(
            "/api/auth/otp/verify/",
            {"phone": "08031234567", "code": "123456"},
            format="json",
        )
        assert response.status_code == 400
        assert "Too many attempts" in response.data["detail"]

    def test_me_requires_authentication(self, api_client):
        response = api_client.get("/api/me/")
        assert response.status_code == 401


@pytest.mark.django_db
class TestFCMToken:
    def test_register_and_delete_fcm_token(self, api_client, user_payload):
        register = api_client.post("/api/auth/register/", user_payload, format="json")
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {register.data['access']}")

        created = api_client.post(
            "/api/me/fcm-token/",
            {"token": "fcm-device-token-1", "platform": "android"},
            format="json",
        )
        assert created.status_code == 201

        deleted = api_client.delete(
            "/api/me/fcm-token/",
            {"token": "fcm-device-token-1"},
            format="json",
        )
        assert deleted.status_code == 204
