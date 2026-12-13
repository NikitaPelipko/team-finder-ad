from datetime import timedelta
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from projects.models import Project, Skill
from users.models import User


class ApiTests(TestCase):
    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        storage = patch.object(User._meta.get_field("avatar"), "storage", FileSystemStorage(location=media.name))
        storage.start()
        self.addCleanup(storage.stop)
        self.client = APIClient()
        self.owner = User.objects.create_user("owner@example.org", "test-pass", name="Иван", surname="Ли", phone="123")
        self.member = User.objects.create_user("member@example.org", "test-pass", name="Анна", surname="Ли", phone="124")

    def authorize(self, user):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + str(RefreshToken.for_user(user).access_token))

    def test_bearer_authentication(self):
        client = APIClient(enforce_csrf_checks=True)
        data = {"name": "Алиса", "surname": "Ли", "email": "new@example.org", "password": "teamfinder123!"}
        registered = client.post("/api/v1/register/", data, format="json")
        self.assertEqual(registered.status_code, 201)
        self.assertNotIn("password", registered.data)
        self.assertEqual(client.get("/api/v1/me/").status_code, 401)
        login = client.post("/api/v1/token/", data, format="json")
        self.assertEqual(login.status_code, 200)
        self.assertNotIn("sessionid", login.cookies)
        self.assertNotIn("csrftoken", login.cookies)
        refresh = login.data["refresh"]
        client.credentials(HTTP_AUTHORIZATION="Bearer " + refresh)
        self.assertEqual(client.get("/api/v1/me/").status_code, 401)
        expired = AccessToken(login.data["access"])
        expired.set_exp(lifetime=timedelta(seconds=-1))
        client.credentials(HTTP_AUTHORIZATION="Bearer " + str(expired))
        self.assertEqual(client.get("/api/v1/me/").status_code, 401)
        renewed = client.post("/api/v1/token/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(renewed.status_code, 200)
        client.credentials(HTTP_AUTHORIZATION="Bearer " + renewed.data["access"])
        self.assertEqual(client.patch("/api/v1/me/", {"about": "Python", "skills": ["Go", "go"]}, format="json").status_code, 200)
        self.assertEqual(len(client.get("/api/v1/me/").data["skills"]), 1)
        png = BytesIO()
        Image.new("RGB", (4, 4), "blue").save(png, "PNG")
        upload = SimpleUploadedFile("avatar.png", png.getvalue(), content_type="image/png")
        result = client.patch("/api/v1/me/", {"avatar": upload, "skills": ""}, format="multipart")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["skills"], [])
        self.assertEqual(b"".join(client.get(result.data["avatar"]).streaming_content), png.getvalue())
        self.assertEqual(client.post("/api/v1/me/password/", {"old_password": data["password"], "new_password": "updated-12345!"}, format="json").status_code, 204)
        self.assertEqual(client.get("/api/v1/me/").status_code, 401)
        self.assertEqual(client.post("/api/v1/token/refresh/", {"refresh": refresh}, format="json").status_code, 401)
        self.assertEqual(client.post("/api/v1/token/", {"email": data["email"], "password": "updated-12345!"}, format="json").status_code, 200)

    def test_disabled_and_deleted_accounts(self):
        token = RefreshToken.for_user(self.owner)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + str(token.access_token))
        self.owner.is_active = False
        self.owner.save(update_fields=["is_active"])
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 401)
        self.assertEqual(self.client.post("/api/v1/token/refresh/", {"refresh": str(token)}, format="json").status_code, 401)
        self.owner.delete()
        self.assertEqual(self.client.post("/api/v1/token/refresh/", {"refresh": str(token)}, format="json").status_code, 401)

    def test_admin_session_cookie_does_not_authenticate_api(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 401)

    def test_page_routes_belong_to_frontend(self):
        for page in ("/", "/users/login/", "/users/edit-profile/", "/project/list/", "/projects/create-project"):
            self.assertEqual(self.client.get(page).status_code, 404)
            self.assertEqual(self.client.post(page).status_code, 404)

    def test_project_workflow(self):
        self.authorize(self.owner)
        created = self.client.post("/api/v1/projects/", {"name": "TeamFinder"}, format="json")
        self.assertEqual(created.status_code, 201)
        pk = created.data["id"]
        url = f"/api/v1/projects/{pk}/"
        skill = self.client.post(url + "skills/", {"name": "Python"}, format="json").data
        self.authorize(self.member)
        self.assertEqual(self.client.delete(url + "skills/" + str(skill["id"]) + "/").status_code, 403)
        self.assertEqual(self.client.patch(url, {"status": "closed"}, format="json").status_code, 403)
        self.assertTrue(self.client.post(url + "toggle-favorite/").data["favorited"])
        self.assertTrue(self.client.post(url + "toggle-participate/").data["participating"])
        self.assertEqual(self.client.get("/api/v1/me/favorites/").data["count"], 1)
        self.assertTrue(self.client.get(url).data["is_favorite"])
        detail = self.client.get(url).data
        self.assertEqual(detail["participants_count"], 1)
        self.assertTrue(detail["is_participant"])
        self.assertNotIn("participants", detail)
        guest = APIClient().get(url).data
        self.assertFalse(guest["is_participant"])
        self.assertNotIn("participants", guest)
        for name in ("owners-of-favorite-projects", "owners-of-participating-projects"):
            self.assertEqual(self.client.get("/api/v1/users/", {"filter": name}).data["results"][0]["id"], self.owner.pk)
        self.authorize(self.owner)
        detail = self.client.get(url).data
        self.assertFalse(detail["is_participant"])
        self.assertEqual([person["id"] for person in detail["participants"]], [self.member.pk])
        for name in ("interested-in-my-projects", "participants-of-my-projects"):
            self.assertEqual(self.client.get("/api/v1/users/", {"filter": name}).data["results"][0]["id"], self.member.pk)
        self.assertEqual(self.client.get("/api/v1/me/favorites/").data["count"], 0)
        self.assertEqual(self.client.get("/api/v1/projects/?skill=python").data["count"], 1)
        self.assertEqual(self.client.patch(url, {"status": "closed"}, format="json").status_code, 200)
        self.authorize(self.member)
        self.assertFalse(self.client.post(url + "toggle-participate/").data["participating"])
        self.assertFalse(self.client.get(url).data["is_participant"])
        self.assertEqual(self.client.post(url + "toggle-participate/").status_code, 409)
        self.assertFalse(self.client.post(url + "toggle-favorite/").data["favorited"])
        self.assertEqual(self.client.get("/api/v1/me/favorites/").data["count"], 0)
        self.assertEqual(self.client.get("/api/v1/projects/").data["results"][0]["status"], "closed")

    def test_project_actions(self):
        project = Project.objects.create(name="Test", owner=self.owner)
        url = f"/api/v1/projects/{project.pk}/"
        favorite = url + "toggle-favorite/"
        participate = url + "toggle-participate/"
        complete = url + "complete/"
        for endpoint in (favorite, participate, complete):
            self.assertEqual(self.client.post(endpoint).status_code, 401)
        self.authorize(self.member)
        self.assertEqual(self.client.post(complete).status_code, 403)
        for expected in (True, False):
            self.assertEqual(self.client.post(favorite).json(), {"status": "ok", "favorited": expected})
            self.assertEqual(self.member.favorites.filter(pk=project.pk).exists(), expected)
        self.assertEqual(self.client.post(participate).json(), {"status": "ok", "participating": True})
        self.authorize(self.owner)
        self.assertEqual(self.client.post(participate).status_code, 403)
        self.assertEqual(self.client.post(complete).json(), {"status": "ok", "project_status": "closed"})
        self.assertEqual(self.client.post(complete).status_code, 409)
        self.authorize(self.member)
        self.assertEqual(self.client.post(participate).json(), {"status": "ok", "participating": False})
        self.assertEqual(self.client.post(participate).status_code, 409)
        self.assertFalse(project.participants.exists())

    def test_public_directories(self):
        self.owner.date_joined = self.member.date_joined + timedelta(days=1)
        self.owner.save(update_fields=["date_joined"])
        for selected in ("participants-of-my-projects", "unknown"):
            people = self.client.get("/api/v1/users/", {"filter": selected}).data["results"]
            self.assertEqual([p["id"] for p in people], [self.member.pk, self.owner.pk])
        Project.objects.create(name="First", owner=self.owner)
        Project.objects.create(name="Second", owner=self.owner, status=Project.Status.CLOSED)
        projects = self.client.get("/api/v1/projects/").data["results"]
        self.assertEqual([p["name"] for p in projects], ["Second", "First"])
        self.authorize(self.member)
        self.assertEqual(self.client.get("/api/v1/users/?filter=unknown").status_code, 400)

    def test_directory_and_admin(self):
        for i in range(13):
            Project.objects.create(name=str(i), owner=self.owner)
            Skill.objects.create(name=f"Tech {i}")
        self.assertEqual(len(self.client.get("/api/v1/projects/").data["results"]), 12)
        self.assertEqual(len(self.client.get("/api/v1/projects/?page=2").data["results"]), 1)
        self.assertEqual(len(self.client.get("/api/v1/skills/?q=tech").data), 10)
        self.authorize(self.member)
        self.client.post("/api/v1/me/skills/", {"name": "Tech 1"}, format="json")
        self.assertEqual(self.client.get("/api/v1/users/?skill=Tech%201").data["count"], 1)
        url = f"/api/v1/admin/users/{self.owner.pk}/"
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.member.is_superuser = self.member.is_staff = True
        self.member.save()
        self.assertEqual(self.client.post(url + "password/", {"new_password": "other-pass123!"}, format="json").status_code, 204)
        self.assertEqual(self.client.patch(url, {"is_active": False}, format="json").status_code, 204)
        accounts = self.client.get("/api/v1/admin/users/").data["results"]
        self.assertTrue(any(row["id"] == self.owner.pk and not row["is_active"] for row in accounts))
        self.assertEqual(self.client.get(f"/api/v1/users/{self.owner.pk}/").status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 204)
