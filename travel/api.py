from rest_framework import permissions, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.generics import get_object_or_404

from .models import TravelProject, ProjectPlace
from .serializers import ProjectPlaceSerializer, TravelProjectSerializer

class TravelProjectViewset(viewsets.ModelViewSet):
    model = TravelProject
    serializer_class = TravelProjectSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return TravelProject.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_destroy(self, instance):
        if instance.places.filter(visited=True).exists():
            raise ValidationError("Cannot delete project with visited places")
        instance.delete()


class ProjectPlaceViewset(viewsets.ModelViewSet):
    serializer_class = ProjectPlaceSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ProjectPlace.objects.select_related("artwork").filter(project=self.get_project())

    def get_project(self) -> TravelProject:
        return get_object_or_404(
            TravelProject,
            pk=self.kwargs["project_id"],
            owner=self.request.user,
        )

    def perform_create(self, serializer):
        project_id = self.kwargs.get("project_id")
        serializer.save(project_id=project_id)
