from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "projects"
urlpatterns = [
    path("project/list/", views.ProjectListView.as_view(), name="list"),
    path(
        "projects/list/",
        RedirectView.as_view(pattern_name="projects:list", query_string=True),
    ),
    path(
        "projects/favorites/", views.FavoritesView.as_view(), name="favorites"
    ),
    path(
        "projects/create-project/",
        views.ProjectCreateView.as_view(),
        name="create",
    ),
    path(
        "projects/<int:project_id>/",
        views.ProjectDetailView.as_view(),
        name="detail",
    ),
    path(
        "projects/<int:project_id>/edit/",
        views.ProjectUpdateView.as_view(),
        name="edit",
    ),
    path(
        "projects/<int:project_id>/complete/",
        views.CompleteProjectView.as_view(),
        name="complete",
    ),
    path(
        "projects/<int:project_id>/toggle-favorite/",
        views.ToggleFavoriteView.as_view(),
        name="favorite",
    ),
    path(
        "projects/<int:project_id>/toggle-participate/",
        views.ToggleParticipationView.as_view(),
        name="participate",
    ),
    path(
        "projects/<int:project_id>/toggle-participate",
        views.ToggleParticipationView.as_view(),
    ),
]
