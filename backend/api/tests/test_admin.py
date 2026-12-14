from http import HTTPStatus

from projects.models import Project

from .base import ApiTestCase


class AdminTests(ApiTestCase):
    def setUp(self):
        self.url = f"/api/v1/admin/users/{self.owner.pk}/"
        self.member.is_superuser = self.member.is_staff = True
        self.member.save()
        self.authorize(self.member)

    def test_regular_user_cannot_manage_accounts(self):
        self.authorize(self.owner)
        self.assertEqual(
            self.client.get("/api/v1/admin/users/").status_code,
            HTTPStatus.FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(self.url, {"is_active": False}).status_code,
            HTTPStatus.FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(self.url + "password/").status_code,
            HTTPStatus.FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(self.url).status_code, HTTPStatus.FORBIDDEN
        )

    def test_admin_can_reset_password(self):
        data = {"new_password": "other-pass123!"}
        self.assertEqual(
            self.client.post(
                self.url + "password/", data, format="json"
            ).status_code,
            HTTPStatus.NO_CONTENT,
        )
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password(data["new_password"]))

    def test_blocked_accounts_remain_visible_to_admin_until_deleted(self):
        result = self.client.patch(
            self.url, {"is_active": False}, format="json"
        )
        self.assertEqual(result.status_code, HTTPStatus.NO_CONTENT)
        accounts = self.client.get("/api/v1/admin/users/").data["results"]
        self.assertTrue(
            any(
                row["id"] == self.owner.pk and not row["is_active"]
                for row in accounts
            )
        )
        self.assertEqual(
            self.client.get(f"/api/v1/users/{self.owner.pk}/").status_code,
            HTTPStatus.NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(self.url).status_code, HTTPStatus.NO_CONTENT
        )
        accounts = self.client.get("/api/v1/admin/users/").data["results"]
        self.assertNotIn(self.owner.pk, [row["id"] for row in accounts])

    def test_admin_can_edit_and_delete_another_users_project(self):
        project = Project.objects.create(name="First", owner=self.owner)
        url = f"/api/v1/projects/{project.pk}/"
        self.assertEqual(
            self.client.patch(url, {"name": "Updated"}).status_code,
            HTTPStatus.OK,
        )
        project.refresh_from_db()
        self.assertEqual(project.name, "Updated")
        self.assertEqual(
            self.client.delete(url).status_code, HTTPStatus.NO_CONTENT
        )
        self.assertEqual(
            self.client.get(url).status_code, HTTPStatus.NOT_FOUND
        )
