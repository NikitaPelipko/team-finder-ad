from http import HTTPStatus

from django.test import Client

from users.models import User

from .base import SiteTestCase


class AuthenticationTests(SiteTestCase):
    registration = {
        "name": "Алиса",
        "surname": "Ли",
        "email": "new@example.org",
        "password": "  LongPass1!  ",
    }

    def test_registration_creates_avatar_and_redirects_to_login(self):
        response = self.client.post("/users/register/", self.registration)
        self.assertRedirects(response, "/users/login/")
        user = User.objects.get(email=self.registration["email"])
        self.assertTrue(user.check_password(self.registration["password"]))
        self.assertNotIn("_auth_user_id", self.client.session)
        avatar = self.client.get(user.avatar.url)
        content = b"".join(avatar.streaming_content)
        self.assertEqual(avatar["Content-Type"], "image/png")
        self.assertTrue(content.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_registration_rejects_missing_fields(self):
        for field in self.registration:
            with self.subTest(field=field):
                payload = self.registration.copy()
                del payload[field]
                result = self.client.post("/users/register/", payload)
                self.assertIn(field, result.context["form"].errors)
        self.assertEqual(User.objects.count(), 2)

    def test_duplicate_email(self):
        data = {**self.registration, "email": self.owner.email}
        response = self.client.post("/users/register/", data)
        self.assertIn("email", response.context["form"].errors)

    def test_login_uses_session_and_ignores_external_next(self):
        response = self.client.post(
            "/users/login/",
            {
                "email": self.owner.email,
                "password": "test-pass",
                "next": "https://example.org/",
            },
        )
        self.assertRedirects(response, "/project/list/")
        self.assertEqual(
            self.client.session["_auth_user_id"], str(self.owner.pk)
        )

    def test_invalid_login(self):
        result = self.client.post(
            "/users/login/", {"email": self.owner.email, "password": "wrong"}
        )
        self.assertContains(result, "Неверный email или пароль")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_protected_pages_require_login(self):
        for path in (
            "/projects/favorites/",
            "/projects/create-project/",
            "/users/change-password/",
            "/users/edit-profile/",
        ):
            with self.subTest(path=path):
                self.assertRedirects(
                    self.client.get(path), "/users/login/?next=" + path
                )

    def test_logout_requires_post(self):
        self.client.force_login(self.owner)
        self.assertEqual(
            self.client.get("/users/logout/").status_code,
            HTTPStatus.METHOD_NOT_ALLOWED,
        )
        self.assertRedirects(
            self.client.post("/users/logout/"), "/project/list/"
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_csrf_required_for_login(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(
            client.post("/users/login/").status_code, HTTPStatus.FORBIDDEN
        )

    def test_password_change_keeps_current_session_only(self):
        other = Client()
        other.force_login(self.owner)
        self.client.force_login(self.owner)
        data = {
            "old_password": "test-pass",
            "new_password1": "Changed-pass42!",
            "new_password2": "Changed-pass42!",
        }
        response = self.client.post("/users/change-password/", data)
        self.assertRedirects(response, f"/users/{self.owner.pk}/")
        self.assertEqual(
            self.client.get("/users/edit-profile/").status_code, HTTPStatus.OK
        )
        self.assertEqual(
            other.get("/users/edit-profile/").status_code, HTTPStatus.FOUND
        )

    def test_wrong_old_password(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            "/users/change-password/",
            {
                "old_password": "wrong",
                "new_password1": "Changed-pass42!",
                "new_password2": "Changed-pass42!",
            },
        )
        self.assertIn("old_password", response.context["form"].errors)
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password("test-pass"))
