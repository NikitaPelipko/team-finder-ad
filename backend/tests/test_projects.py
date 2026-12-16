from http import HTTPStatus

from django.test import Client

from projects.models import Project

from .base import SiteTestCase


class ProjectTests(SiteTestCase):
    def setUp(self):
        self.project = Project.objects.create(
            name="TeamFinder", owner=self.owner
        )
        self.url = f"/projects/{self.project.pk}/"

    def test_root_redirects_to_rendered_catalog(self):
        self.assertRedirects(self.client.get("/"), "/project/list/")
        response = self.client.get("/project/list/")
        self.assertTemplateUsed(response, "projects/project_list.html")
        self.assertContains(response, self.project.name)
        self.assertNotContains(response, "toggle-favorite")

    def test_catalog_includes_closed_projects_and_paginates(self):
        for i in range(12):
            Project.objects.create(
                name=str(i), owner=self.owner, status="closed"
            )
        first = self.client.get("/project/list/").context["page_obj"]
        second = self.client.get("/project/list/?page=2").context["page_obj"]
        self.assertEqual((len(first), len(second)), (12, 1))
        self.assertEqual(first[0].name, "11")
        self.assertEqual(second[0], self.project)

    def test_create_adds_current_user_as_owner_and_member(self):
        self.client.force_login(self.member)
        data = {
            "name": "New",
            "status": "open",
            "owner": self.owner.pk,
            "skill_names": "Go",
        }
        response = self.client.post("/projects/create-project/", data)
        project = Project.objects.get(name="New")
        self.assertRedirects(response, f"/projects/{project.pk}/")
        self.assertEqual(project.owner, self.member)
        self.assertTrue(project.participants.contains(self.member))
        self.assertEqual(project.skills.get().name, "Go")

    def test_project_forms_share_skills_and_preserve_edit_mode(self):
        self.client.force_login(self.owner)
        self.project.skills.create(name="Python")
        for path, editing in (
            ("/projects/create-project/", False),
            (self.url + "edit/", True),
        ):
            with self.subTest(path=path):
                response = self.client.post(path, {"name": " "})
                self.assertEqual(response.context["is_edit"], editing)
                self.assertContains(response, 'value="Python"')
                self.assertIn("name", response.context["form"].errors)

    def test_invalid_project(self):
        self.client.force_login(self.owner)
        for data in (
            {"name": " "},
            {"status": "draft"},
            {"github_url": "https://github.com.invalid/"},
        ):
            result = self.client.post(
                "/projects/create-project/",
                {"name": "New", "status": "open", **data},
            )
            self.assertTrue(result.context["form"].errors)
        self.assertEqual(Project.objects.count(), 1)

    def test_edit_prefills_fields_and_checks_owner(self):
        url = self.url + "edit/"
        self.client.force_login(self.member)
        data = {"name": "Edit", "status": "open"}
        self.assertEqual(
            self.client.post(url, data).status_code, HTTPStatus.FORBIDDEN
        )
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(url), self.project.name)
        self.assertRedirects(self.client.post(url, data), self.url)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, "Edit")

    def test_guest_cannot_mutate(self):
        for action in ("toggle-favorite", "toggle-participate", "complete"):
            self.assertEqual(
                self.client.post(self.url + action + "/").status_code,
                HTTPStatus.FOUND,
            )
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, "open")

    def test_post_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.member)
        url = self.url + "toggle-favorite/"
        self.assertEqual(
            client.get(url).status_code, HTTPStatus.METHOD_NOT_ALLOWED
        )
        self.assertEqual(client.post(url).status_code, HTTPStatus.FORBIDDEN)
        client.get(self.url)
        token = client.cookies["csrftoken"].value
        self.assertEqual(
            client.post(url, {"csrfmiddlewaretoken": token}).status_code,
            HTTPStatus.OK,
        )

    def test_complete_once_by_owner(self):
        url = self.url + "complete/"
        self.client.force_login(self.member)
        self.assertEqual(
            self.client.post(url).status_code, HTTPStatus.FORBIDDEN
        )
        self.client.force_login(self.owner)
        self.assertEqual(
            self.client.post(url).json(),
            {"status": "ok", "project_status": "closed"},
        )
        self.assertEqual(
            self.client.post(url).status_code, HTTPStatus.CONFLICT
        )

    def test_toggle_favorites(self):
        self.client.force_login(self.member)
        for expected in [True, False]:
            result = self.client.post(self.url + "toggle-favorite/")
            self.assertEqual(
                result.json(), {"status": "ok", "favorited": expected}
            )
            page = self.client.get("/projects/favorites/")
            self.assertTemplateUsed(page, "projects/favorite_projects.html")
            self.assertEqual(
                self.project in page.context["projects"], expected
            )

    def test_private_favorites(self):
        self.owner.favorites.add(self.project)
        self.client.force_login(self.member)
        page = self.client.get("/projects/favorites/")
        self.assertFalse(page.context["projects"].exists())

    def test_participant_list_visible_to_owner(self):
        self.client.force_login(self.member)
        self.assertTrue(
            self.client.post(self.url + "toggle-participate/").json()[
                "participating"
            ]
        )
        page = self.client.get(self.url)
        self.assertNotContains(page, "participants-list")
        self.assertContains(page, "Отказаться от участия")
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.url), "participants-list")

    def test_closed_project_allows_only_leaving(self):
        self.project.participants.add(self.member)
        self.project.status = "closed"
        self.project.save()
        self.client.force_login(self.member)
        url = self.url + "toggle-participate"
        self.assertFalse(self.client.post(url).json()["participating"])
        self.assertEqual(
            self.client.post(url).status_code, HTTPStatus.CONFLICT
        )
