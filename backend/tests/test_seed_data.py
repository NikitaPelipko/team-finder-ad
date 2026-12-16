from io import StringIO

from django.core.management import call_command
from django.test import override_settings

from projects.models import Project, Skill
from users.models import User

from .base import SiteTestCase


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"]
)
class SeedDataTests(SiteTestCase):
    """Проверки автоматической и ручной загрузки демоданных."""

    @override_settings(SEED_DEMO_DATA=False)
    def test_disabled_startup_leaves_database_untouched(self):
        call_command("seed_data", "--if-enabled", stdout=StringIO())
        self.assertEqual(User.objects.count(), 2)
        self.assertFalse(Project.objects.exists())
        self.assertFalse(Skill.objects.exists())

    @override_settings(SEED_DEMO_DATA=True)
    def test_demo_accounts_have_projects_and_distinct_filters(self):
        Skill.objects.create(name="python")
        call_command("seed_data", "--if-enabled", stdout=StringIO())
        users = User.objects.filter(email__endswith="@teamfinder.test")
        self.assertEqual(users.count(), 14)
        self.assertFalse(users.filter(owned_projects=None).exists())
        self.assertFalse(users.filter(is_staff=True).exists())
        self.assertEqual(Project.objects.count(), 14)
        self.assertTrue(Project.objects.filter(status="closed").exists())
        self.assertEqual(
            Skill.objects.filter(name__iexact="python").count(), 1
        )
        user = users.get(email="demo1@teamfinder.test")
        self.assertTrue(user.check_password("TeamFinderDemo42!"))
        self.client.force_login(user)
        results = set()
        for name in (
            "owners-of-favorite-projects",
            "owners-of-participating-projects",
            "interested-in-my-projects",
            "participants-of-my-projects",
        ):
            rows = self.client.get("/users/list/", {"filter": name}).context[
                "participants"
            ]
            self.assertEqual(len(rows), 2)
            results.add(tuple(row.pk for row in rows))
        self.assertEqual(len(results), 4)

    @override_settings(SEED_DEMO_DATA=False)
    def test_manual_rerun_preserves_changes(self):
        call_command("seed_data", stdout=StringIO())
        user = User.objects.get(email="demo1@teamfinder.test")
        user.favorites.clear()
        user.owned_projects.update(name="Новое название")
        call_command("seed_data", stdout=StringIO())
        self.assertEqual(User.objects.count(), 16)
        self.assertEqual(Project.objects.count(), 14)
        self.assertFalse(user.favorites.exists())
        self.assertEqual(user.owned_projects.get().name, "Новое название")
