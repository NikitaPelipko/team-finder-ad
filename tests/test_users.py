from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from projects.models import Project, Skill
from users.models import User
from .base import SiteTestCase


class UserTests(SiteTestCase):
    def setUp(self):
        self.payload = {
            "name": "Пётр",
            "surname": "Ли",
            "email": self.owner.email,
            "phone": "89000000001",
            "skill_names": "Go, go",
        }

    def test_public_profile(self):
        project = Project.objects.create(owner=self.owner, name="Cards")
        response = self.client.get(f"/users/{self.owner.pk}/")
        self.assertTemplateUsed(response, "users/user-details.html")
        self.assertEqual(response.context["user"], self.owner)
        self.assertContains(response, project.name)
        self.assertNotContains(response, "Изменить навыки")

    def test_profile_update_with_skills(self):
        self.client.force_login(self.owner)
        response = self.client.post("/users/edit-profile/", self.payload)
        self.assertRedirects(response, f"/users/{self.owner.pk}/")
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.name, "Пётр")
        self.assertEqual(self.owner.phone, "+79000000001")
        self.assertEqual(self.owner.skills.get().name, "Go")

    def test_profile_preserves_project_order_and_participant_counts(self):
        older = Project.objects.create(owner=self.owner, name="A")
        newer = Project.objects.create(owner=self.owner, name="B")
        older.participants.add(self.member)
        response = self.client.get(f"/users/{self.owner.pk}/")
        projects = response.context["projects"]
        self.assertEqual(
            [(p.name, p.participants_count) for p in projects],
            [(newer.name, 0), (older.name, 1)],
        )

    def test_profile_rejects_lookalike_github_domain(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            "/users/edit-profile/",
            {**self.payload, "github_url": "https://github.com.invalid/user"},
        )
        self.assertIn("github_url", response.context["form"].errors)
        self.assertFalse(self.owner.skills.exists())

    def test_phone_validation(self):
        self.client.force_login(self.owner)
        for phone in ("123", "89000000002", "+79000000002"):
            response = self.client.post(
                "/users/edit-profile/", {**self.payload, "phone": phone}
            )
            self.assertIn("phone", response.context["form"].errors)
        self.assertFalse(Skill.objects.exists())

    def test_avatar_update_and_clear_skills(self):
        self.owner.skills.add(Skill.objects.create(name="Go"))
        self.client.force_login(self.owner)
        png = BytesIO()
        Image.new("RGB", (4, 4), "blue").save(png, "PNG")
        upload = SimpleUploadedFile(
            "test.png", png.getvalue(), content_type="image/png"
        )
        self.client.post(
            "/users/edit-profile/",
            {**self.payload, "avatar": upload, "skill_names": ""},
        )
        self.assertFalse(self.owner.skills.exists())
        response = self.client.get(self.owner.avatar.url)
        self.assertEqual(b"".join(response.streaming_content), png.getvalue())

    def test_directory_paginates_by_registration_date(self):
        self.owner.date_joined = self.member.date_joined + timedelta(days=1)
        self.owner.save(update_fields=["date_joined"])
        User.objects.bulk_create(
            [
                User(
                    email=f"user{i}@example.org",
                    name="Аня",
                    surname="Ли",
                    phone="123",
                    avatar="test.png",
                )
                for i in range(11)
            ]
        )
        first = self.client.get("/users/list/").context["page_obj"]
        second = self.client.get("/users/list/?page=2").context["page_obj"]
        self.assertEqual((len(first), len(second)), (12, 1))
        self.assertEqual(first[0], self.owner)
        self.assertEqual(second[0], self.member)

    def test_personal_filters_distinguish_favorites_from_participation(self):
        other = User.objects.create_user(
            "other@example.org", name="Алиса", surname="Ли", phone="125"
        )
        self.client.force_login(self.member)
        for i in range(2):
            mine = Project.objects.create(name=f"Mine {i}", owner=self.member)
            other.favorites.add(mine)
            mine.participants.add(self.owner)
            self.member.favorites.add(
                Project.objects.create(name=f"Saved {i}", owner=self.owner)
            )
            Project.objects.create(
                name=f"Joined {i}", owner=other
            ).participants.add(self.member)
        filters = {
            "owners-of-favorite-projects": self.owner,
            "owners-of-participating-projects": other,
            "interested-in-my-projects": other,
            "participants-of-my-projects": self.owner,
        }
        for name, person in filters.items():
            with self.subTest(name=name):
                response = self.client.get("/users/list/", {"filter": name})
                self.assertEqual(response.context["active_skill"], name)
                self.assertEqual(
                    list(response.context["participants"]), [person]
                )

    def test_guest_filters_ignored(self):
        response = self.client.get(
            "/users/list/?filter=participants-of-my-projects"
        )
        self.assertTemplateUsed(response, "users/participants.html")
        self.assertEqual(response.context["participants"].count(), 2)
        self.assertIsNone(response.context["active_skill"])

    def test_invalid_page_keeps_catalog_available(self):
        for path in ("/users/list/", "/project/list/"):
            with self.subTest(path=path):
                response = self.client.get(path, {"page": "invalid"})
                self.assertEqual(response.context["page_obj"].number, 1)
