from django.urls import path, include
from rest_framework import routers
from . import api

router = routers.SimpleRouter()
router.register("projects", api.TravelProjectViewset, basename='projects')

urlpatterns = [
    # project endpoints (auto-generated)
    path("", include(router.urls)),

    # nested places endpoints (manual)
    path(
        "projects/<int:project_id>/places/",
        api.ProjectPlaceViewset.as_view({
            "get": "list",
            "post": "create",
        }),
    ),
    path(
        "projects/<int:project_id>/places/<int:pk>/",
        api.ProjectPlaceViewset.as_view({
            "get": "retrieve",
            "patch": "partial_update",
            "delete": "destroy",
        }),
    ),
]
