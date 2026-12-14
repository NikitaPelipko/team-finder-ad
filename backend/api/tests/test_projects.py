from datetime import timedelta
from http import HTTPStatus

from projects.models import Project
from team_finder.constants import PROJECT_NAME_MAX_LENGTH

from .base import ApiTestCase


class ProjectTests(ApiTestCase):
    def setUp(self):
        self.project = Project.objects.create(
            name="TeamFinder", owner=self.owner
        )
        self.url = f"/api/v1/projects/{self.project.pk}/"

    def test_guest_can_read_but_cannot_change_projects_or_see_favorites(self):
        self.assertEqual(self.client.get(self.url).status_code, HTTPStatus.OK)
        self.assertEqual(
            self.client.get("/api/v1/me/favorites/").status_code,
            HTTPStatus.UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post("/api/v1/projects/", {"name": "New"}).status_code,
            HTTPStatus.UNAUTHORIZED,
        )
        for action in ("toggle-favorite", "toggle-participate", "complete"):
            with self.subTest(action=action):
                self.assertEqual(
                    self.client.post(f"{self.url}{action}/").status_code,
                    HTTPStatus.UNAUTHORIZED,
                )

    def test_status_labels_are_localized_without_changing_api_values(self):
        for value, label in (("open", "Открыт"), ("closed", "Закрыт")):
            with self.subTest(value=value):
                self.project.status = value
                self.project.save(update_fields=["status"])
                self.assertEqual(self.project.get_status_display(), label)
                self.assertEqual(
                    self.client.get(self.url).data["status"], value
                )

    def test_creation_uses_authenticated_owner(self):
        self.authorize(self.member)
        payload = {"name": "New", "owner": self.owner.pk}
        result = self.client.post("/api/v1/projects/", payload, format="json")
        self.assertEqual(result.status_code, HTTPStatus.CREATED)
        self.assertEqual(result.data["owner"]["id"], self.member.pk)
        self.assertEqual(result.data["status"], "open")

    def test_invalid_projects_are_not_saved(self):
        self.authorize(self.owner)
        for data in (
            {},
            {"name": " "},
            {"name": "x" * (PROJECT_NAME_MAX_LENGTH + 1)},
            {"name": "New", "status": "draft"},
        ):
            with self.subTest(data=data):
                result = self.client.post(
                    "/api/v1/projects/", data, format="json"
                )
                self.assertEqual(result.status_code, HTTPStatus.BAD_REQUEST)
        self.assertEqual(Project.objects.count(), 1)

    def test_directory_paginates_all_statuses_by_creation_date(self):
        for i in range(12):
            Project.objects.create(name=str(i), owner=self.owner)
        Project.objects.filter(pk=self.project.pk).update(
            status="closed",
            created_at=self.project.created_at + timedelta(days=1),
        )
        first = self.client.get("/api/v1/projects/").data["results"]
        second = self.client.get("/api/v1/projects/?page=2").data["results"]
        self.assertEqual((len(first), len(second)), (12, 1))
        self.assertEqual(first[0]["id"], self.project.pk)
        self.assertEqual(first[0]["status"], "closed")
        self.assertEqual(len({row["id"] for row in first + second}), 13)

    def test_only_owner_can_edit_without_admin_permissions(self):
        self.authorize(self.member)
        self.assertEqual(
            self.client.patch(self.url, {"status": "closed"}).status_code,
            HTTPStatus.FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(self.url).status_code, HTTPStatus.FORBIDDEN
        )
        self.authorize(self.owner)
        response = self.client.patch(
            self.url, {"name": "Updated"}, format="json"
        )
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Updated")
        self.assertEqual(self.project.status, "open")

    def test_only_owner_can_complete_an_open_project_once(self):
        url = self.url + "complete/"
        self.authorize(self.member)
        self.assertEqual(
            self.client.post(url).status_code, HTTPStatus.FORBIDDEN
        )
        self.authorize(self.owner)
        self.assertEqual(
            self.client.post(url).json(),
            {"status": "ok", "project_status": "closed"},
        )
        self.assertEqual(
            self.client.post(url).status_code, HTTPStatus.CONFLICT
        )
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "closed")

    def test_favorite_toggle_updates_detail_and_private_list(self):
        self.authorize(self.member)
        for expected in (True, False):
            result = self.client.post(self.url + "toggle-favorite/")
            self.assertEqual(
                result.json(), {"status": "ok", "favorited": expected}
            )
            self.assertEqual(
                self.client.get(self.url).data["is_favorite"], expected
            )
            rows = self.client.get("/api/v1/me/favorites/").data["results"]
            self.assertEqual(
                [p["id"] for p in rows], [self.project.pk] if expected else []
            )

    def test_favorites_are_isolated_between_users(self):
        self.member.favorites.add(self.project)
        self.authorize(self.owner)
        self.assertEqual(
            self.client.get("/api/v1/me/favorites/").data["count"], 0
        )
        self.assertFalse(self.client.get(self.url).data["is_favorite"])

    def test_members_can_leave_but_not_join_closed_projects(self):
        url = self.url + "toggle-participate/"
        self.authorize(self.owner)
        self.assertEqual(
            self.client.post(url).status_code, HTTPStatus.FORBIDDEN
        )
        self.authorize(self.member)
        self.assertEqual(
            self.client.post(url).json(),
            {"status": "ok", "participating": True},
        )
        self.project.status = "closed"
        self.project.save(update_fields=["status"])
        self.assertEqual(
            self.client.post(url).json(),
            {"status": "ok", "participating": False},
        )
        self.assertEqual(
            self.client.post(url).status_code, HTTPStatus.CONFLICT
        )
        self.assertFalse(self.project.participants.exists())

    def test_only_owner_sees_participant_profiles(self):
        self.project.participants.add(self.member)
        guest = self.client.get(self.url).data
        self.assertFalse(guest["is_participant"])
        self.assertNotIn("participants", guest)
        self.authorize(self.member)
        detail = self.client.get(self.url).data
        self.assertEqual(detail["participants_count"], 1)
        self.assertTrue(detail["is_participant"])
        self.assertNotIn("participants", detail)
        self.authorize(self.owner)
        detail = self.client.get(self.url).data
        self.assertFalse(detail["is_participant"])
        self.assertEqual(
            [p["id"] for p in detail["participants"]], [self.member.pk]
        )

    def test_project_skill_filter_and_edit_permissions(self):
        self.authorize(self.owner)
        url = self.url + "skills/"
        skill = self.client.post(url, {"name": "Python"}, format="json").data
        delete_url = f"{url}{skill['id']}/"
        self.authorize(self.member)
        self.assertEqual(
            self.client.delete(delete_url).status_code, HTTPStatus.FORBIDDEN
        )
        self.assertEqual(
            self.client.get("/api/v1/projects/?skill=python").data["count"], 1
        )
        self.authorize(self.owner)
        self.assertEqual(
            self.client.delete(delete_url).status_code, HTTPStatus.NO_CONTENT
        )
        self.assertEqual(
            self.client.get("/api/v1/projects/?skill=python").data["count"], 0
        )
