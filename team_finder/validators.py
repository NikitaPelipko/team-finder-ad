from urllib.parse import urlsplit

from django.core.exceptions import ValidationError


def clean_github_url(url):
    """Проверяет домен и протокол ссылки на GitHub."""
    if url:
        parts = urlsplit(url)
        if parts.scheme not in ("https", "http") or parts.hostname not in (
            "github.com",
            "www.github.com",
        ):
            raise ValidationError("Укажите ссылку на GitHub.")
    return url
