from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_safe

from .models import User


@require_safe
def avatar_image(request, user_id):
    """Отдаёт аватар пользователя потоком из хранилища."""
    user = get_object_or_404(User, pk=user_id)
    try:
        image = user.avatar.open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    return FileResponse(image)
