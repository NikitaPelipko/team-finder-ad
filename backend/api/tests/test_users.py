from datetime import timedelta
from http import HTTPStatus
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from projects.models import Project, Skill
from users.models import User

from .base import ApiTestCase


class UserTests(ApiTestCase):
    def test_page_routes_belong_to_frontend(self):
        for page in (
            "/",
            "/users/login/",
            "/users/edit-profile/",
            "/project/list/",
            "/projects/create-project",
        ):
            with self.subTest(page=page):
                self.assertEqual(
                    self.client.get(page).status_code, HTTPStatus.NOT_FOUND
                )
                self.assertEqual(
                    self.client.post(page).status_code, HTTPStatus.NOT_FOUND
                )

    def test_profile_update_deduplicates_skills_and_preserves_url(self):
        self.authorize(self.owner)
        url = f"/api/v1/users/{self.owner.pk}/"
        payload = {"name": "Пётр", "about": "Python", "skills": ["Go", "go"]}
        self.assertEqual(
            self.client.patch(
                "/api/v1/me/", payload, format="json"
            ).status_code,
            HTTPStatus.OK,
        )
        profile = self.client.get(url).data
        self.assertEqual(profile["name"], "Пётр")
        self.assertEqual(profile["about"], "Python")
        self.assertEqual(
            [skill["name"] for skill in profile["skills"]], ["Go"]
        )

    def test_multipart_profile_update_replaces_avatar_and_clears_skills(self):
        self.owner.skills.add(Skill.objects.create(name="Go"))
        self.authorize(self.owner)
        png = BytesIO()
        Image.new("RGB", (4, 4), "blue").save(png, "PNG")
        upload = SimpleUploadedFile(
            "avatar.png", png.getvalue(), content_type="image/png"
        )
        data = {"avatar": upload, "skills": ""}
        result = self.client.patch("/api/v1/me/", data, format="multipart")
        self.assertEqual(result.status_code, HTTPStatus.OK)
        self.assertEqual(result.data["skills"], [])
        response = self.client.get(result.data["avatar"])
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
        first = self.client.get("/api/v1/users/").data["results"]
        second = self.client.get("/api/v1/users/?page=2").data["results"]
        self.assertEqual((len(first), len(second)), (12, 1))
        ids = [row["id"] for row in first + second]
        self.assertEqual(ids[0], self.owner.pk)
        self.assertEqual(ids[-1], self.member.pk)
        self.assertEqual(len(set(ids)), 13)

    def test_personal_filters_distinguish_favorites_from_participation(self):
        other = User.objects.create_user(
            "other@example.org", name="Алиса", surname="Ли", phone="125"
        )
        self.authorize(self.member)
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
                rows = self.client.get(
                    "/api/v1/users/", {"filter": name}
                ).data["results"]
                self.assertEqual([row["id"] for row in rows], [person.pk])

    def test_filter_is_ignored_for_guests_and_validated_after_login(self):
        for selected in ("participants-of-my-projects", "unknown"):
            people = self.client.get(
                "/api/v1/users/", {"filter": selected}
            ).data["results"]
            self.assertEqual(
                [p["id"] for p in people], [self.member.pk, self.owner.pk]
            )
        self.authorize(self.member)
        self.assertEqual(
            self.client.get("/api/v1/users/?filter=unknown").status_code,
            HTTPStatus.BAD_REQUEST,
        )

    def test_skill_suggestions_are_limited_and_user_filter_is_exact(self):
        Skill.objects.bulk_create([Skill(name=f"Tech {i}") for i in range(13)])
        self.assertEqual(
            len(self.client.get("/api/v1/skills/?q=tech").data), 10
        )
        self.authorize(self.member)
        self.client.post(
            "/api/v1/me/skills/", {"name": "Tech 1"}, format="json"
        )
        self.owner.skills.add(Skill.objects.get(name="Tech 10"))
        rows = self.client.get("/api/v1/users/?skill=Tech%201").data["results"]
        self.assertEqual([row["id"] for row in rows], [self.member.pk])
