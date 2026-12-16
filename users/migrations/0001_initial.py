import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import users.fields


class Migration(migrations.Migration):
    initial = True
    dependencies = [("auth", "0012_alter_user_first_name_max_length")]

    operations = [
        # Existing installations already have auth_user and both permission
        # tables. New installations create the same starting schema here.
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.AutoField(primary_key=True)),
                ("username", models.CharField(max_length=150, unique=True)),
                ("email", models.EmailField(blank=True)),
                (
                    "name",
                    models.CharField(max_length=150, db_column="first_name"),
                ),
                (
                    "surname",
                    models.CharField(max_length=150, db_column="last_name"),
                ),
                ("password", models.CharField(max_length=128)),
                ("last_login", models.DateTimeField(null=True, blank=True)),
                ("date_joined", models.DateTimeField()),
                ("is_active", models.BooleanField(default=True)),
                ("is_staff", models.BooleanField(default=False)),
                ("is_superuser", models.BooleanField(default=False)),
                ("groups", models.ManyToManyField("auth.Group", blank=True)),
                (
                    "user_permissions",
                    models.ManyToManyField("auth.Permission", blank=True),
                ),
            ],
            options={"db_table": "auth_user"},
        ),
        migrations.CreateModel(
            name="Avatar",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "image",
                    models.ImageField(
                        storage=users.fields.avatar_storage,
                        upload_to="avatars/",
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="+",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
    ]
