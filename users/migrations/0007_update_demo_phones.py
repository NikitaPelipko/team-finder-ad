from django.db import migrations


def update_demo_phones(apps, schema_editor):
    """Заменяет только исходные номера из первого набора демоданных."""
    users = apps.get_model("avatars", "User").objects.using(
        schema_editor.connection.alias
    )
    for index in range(14):
        number = f"00000000{index:02d}"
        if users.filter(phone__in=["+7" + number, "8" + number]).exists():
            continue
        users.filter(
            email=f"demo{index + 1}@teamfinder.test",
            phone=f"+120255501{index:02d}",
        ).update(phone="+7" + number)


class Migration(migrations.Migration):
    dependencies = [("avatars", "0006_simplify_models")]

    operations = [
        migrations.RunPython(update_demo_phones, migrations.RunPython.noop),
    ]
