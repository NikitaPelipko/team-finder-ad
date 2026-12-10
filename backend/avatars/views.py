from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_safe

from .models import Avatar


@require_safe
def avatar_image(request, user_id):
    avatar = get_object_or_404(Avatar, user_id=user_id)
    try:
        image = avatar.image.open("rb")
    except FileNotFoundError as exc:
        raise Http404 from exc
    return FileResponse(image)
