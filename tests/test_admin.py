from http import HTTPStatus

from projects.models import Project

from .base import SiteTestCase


class AdminTests(SiteTestCase):
    def test_regular_user_has_no_admin_access(self):
        self.client.force_login(self.member)
        self.assertEqual(
            self.client.get("/admin/").status_code, HTTPStatus.FOUND
        )

    def test_admin_can_manage_users_and_projects(self):
        self.owner.is_superuser = self.owner.is_staff = True
        self.owner.save()
        self.client.force_login(self.owner)
        project = Project.objects.create(owner=self.member, name="Test")
        for path in (
            "avatars/user/add/",
            f"avatars/user/{self.member.pk}/change/",
            f"avatars/user/{self.member.pk}/password/",
            f"projects/project/{project.pk}/delete/",
        ):
            with self.subTest(path=path):
                self.assertEqual(
                    self.client.get("/admin/" + path).status_code,
                    HTTPStatus.OK,
                )
        response = self.client.post(
            f"/projects/{project.pk}/edit/",
            {"name": "Edited", "status": "open"},
        )
        self.assertRedirects(response, f"/projects/{project.pk}/")

    def test_blocked_account_loses_access(self):
        self.client.force_login(self.owner)
        self.owner.is_active = False
        self.owner.save()
        self.assertEqual(
            self.client.get("/users/edit-profile/").status_code,
            HTTPStatus.FOUND,
        )
        self.assertEqual(
            self.client.get(f"/users/{self.owner.pk}/").status_code,
            HTTPStatus.NOT_FOUND,
        )
