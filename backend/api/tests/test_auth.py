from datetime import timedelta
from http import HTTPStatus

from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from api.serializers import RegistrationSerializer
from users.models import User

from .base import ApiTestCase


class AuthenticationTests(ApiTestCase):
    registration = {
        "name": "Алиса",
        "surname": "Ли",
        "email": "new@example.org",
        "password": "teamfinder123!",
    }

    def test_registration_creates_profile_and_avatar_without_logging_in(self):
        result = self.client.post(
            "/api/v1/register/", self.registration, format="json"
        )
        self.assertEqual(result.status_code, HTTPStatus.CREATED)
        self.assertNotIn("password", result.data)
        user = User.objects.get(email=self.registration["email"])
        self.assertTrue(user.check_password(self.registration["password"]))
        self.assertEqual(
            self.client.get(result.data["avatar"]).headers["Content-Type"],
            "image/png",
        )
        self.assertEqual(
            self.client.get("/api/v1/me/").status_code, HTTPStatus.UNAUTHORIZED
        )

    def test_registration_password_is_write_only_and_preserves_spaces(self):
        password = "  LongPass1!  "
        serializer = RegistrationSerializer(
            data={**self.registration, "password": password}
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        self.assertNotIn("password", serializer.data)
        self.assertTrue(user.check_password(password))

    def test_registration_rejects_duplicate_email_and_missing_fields(self):
        for field in self.registration:
            with self.subTest(field=field):
                payload = self.registration.copy()
                del payload[field]
                response = self.client.post(
                    "/api/v1/register/", payload, format="json"
                )
                self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)
                self.assertIn(field, response.data)
        duplicate = {**self.registration, "email": self.owner.email}
        self.assertEqual(
            self.client.post(
                "/api/v1/register/", duplicate, format="json"
            ).status_code,
            HTTPStatus.BAD_REQUEST,
        )

    def test_login_and_refresh_work_without_session_cookies(self):
        client = APIClient(enforce_csrf_checks=True)
        credentials = {"email": self.owner.email, "password": "test-pass"}
        login = client.post("/api/v1/token/", credentials, format="json")
        self.assertEqual(login.status_code, HTTPStatus.OK)
        self.assertNotIn("sessionid", login.cookies)
        self.assertNotIn("csrftoken", login.cookies)
        renewed = client.post(
            "/api/v1/token/refresh/",
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(renewed.status_code, HTTPStatus.OK)
        for access in (login.data["access"], renewed.data["access"]):
            client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
            self.assertEqual(
                client.get("/api/v1/me/").data["id"], self.owner.pk
            )

    def test_refresh_and_expired_tokens_cannot_authorize_requests(self):
        refresh = self.authorize(self.owner)
        expired = AccessToken.for_user(self.owner)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        for token in (refresh, str(expired)):
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
            self.assertEqual(
                self.client.get("/api/v1/me/").status_code,
                HTTPStatus.UNAUTHORIZED,
            )

    def test_admin_session_cookie_does_not_authenticate_api(self):
        self.client.force_login(self.owner)
        self.assertEqual(
            self.client.get("/api/v1/me/").status_code, HTTPStatus.UNAUTHORIZED
        )

    def test_password_change_revokes_both_tokens(self):
        refresh = self.authorize(self.owner)
        data = {"old_password": "test-pass", "new_password": "updated-12345!"}
        self.assertEqual(
            self.client.post(
                "/api/v1/me/password/", data, format="json"
            ).status_code,
            HTTPStatus.NO_CONTENT,
        )
        self.assertEqual(
            self.client.get("/api/v1/me/").status_code, HTTPStatus.UNAUTHORIZED
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/token/refresh/", {"refresh": refresh}
            ).status_code,
            HTTPStatus.UNAUTHORIZED,
        )
        login = {"email": self.owner.email, "password": data["new_password"]}
        self.assertEqual(
            self.client.post("/api/v1/token/", login).status_code,
            HTTPStatus.OK,
        )

    def test_wrong_current_password_leaves_credentials_unchanged(self):
        self.authorize(self.owner)
        data = {"old_password": "wrong", "new_password": "updated-12345!"}
        response = self.client.post(
            "/api/v1/me/password/", data, format="json"
        )
        self.assertEqual(response.status_code, HTTPStatus.BAD_REQUEST)
        self.assertIn("old_password", response.data)
        self.assertEqual(
            self.client.get("/api/v1/me/").status_code, HTTPStatus.OK
        )

    def test_disabled_and_deleted_accounts_lose_access(self):
        for user in (self.owner, self.member):
            refresh = self.authorize(user)
            if user == self.owner:
                user.is_active = False
                user.save(update_fields=["is_active"])
            else:
                user.delete()
            self.assertEqual(
                self.client.get("/api/v1/me/").status_code,
                HTTPStatus.UNAUTHORIZED,
            )
            result = self.client.post(
                "/api/v1/token/refresh/", {"refresh": refresh}
            )
            self.assertEqual(result.status_code, HTTPStatus.UNAUTHORIZED)
