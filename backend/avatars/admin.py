from django import forms
from django.contrib import admin
from django.db import models
from django.utils.html import format_html

from .models import Avatar


@admin.register(Avatar)
class AvatarAdmin(admin.ModelAdmin):
    readonly_fields = ("image_link",)
    formfield_overrides = {models.ImageField: {"widget": forms.FileInput}}

    @admin.display(description="Аватар")
    def image_link(self, avatar):
        if avatar and avatar.pk:
            return format_html('<a href="{}">Открыть аватар</a>', avatar.url)
        return "—"
