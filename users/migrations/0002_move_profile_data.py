from django.db import migrations, models
from django.db.models import Count, Q
from django.db.models.functions import Length

from users.fields import AvatarField, avatar_storage, initial_avatar


def move_profiles(apps, schema_editor):
    database = schema_editor.connection.alias
    users = apps.get_model("avatars", "User").objects.using(database)
    avatars = apps.get_model("avatars", "Avatar").objects.using(database)
    duplicates = (
        users.values("email").annotate(total=Count("pk")).filter(total__gt=1)
    )
    too_long = users.annotate(n=Length("name"), s=Length("surname")).filter(
        Q(n__gt=124) | Q(s__gt=124)
    )
    if (
        users.filter(email="").exists()
        or duplicates.exists()
        or too_long.exists()
    ):
        raise ValueError(
            "Перед миграцией заполните уникальный email для каждого "
            "пользователя и сократите имена и фамилии длиннее 124 символов "
            "в auth_user."
        )
    for user in users.order_by("pk").iterator():
        key = (
            avatars.filter(user_id=user.pk)
            .values_list("image", flat=True)
            .first()
        )
        user.avatar = key or initial_avatar(user.name or user.username)
        user.save(using=database, update_fields=["avatar"])

    content_types = apps.get_model(
        "contenttypes", "ContentType"
    ).objects.using(database)
    content_types.filter(app_label="auth", model="user").update(
        app_label="avatars"
    )


class Migration(migrations.Migration):
    dependencies = [("avatars", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="user",
            name="avatar",
            field=AvatarField(
                default="", storage=avatar_storage, upload_to="avatars/"
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="user",
            name="phone",
            field=models.CharField(default="", max_length=12),
            preserve_default=False,
        ),
        migrations.RunPython(move_profiles),
        migrations.DeleteModel(name="Avatar"),
        migrations.RemoveField(model_name="user", name="username"),
    ]
