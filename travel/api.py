from rest_framework import viewsets
from rest_framework.exceptions import ValidationError
from .models import TravelProject, ProjectPlace
from .serializers import TravelProjectSerializer, ProjectPlaceSerializer

class TravelProjectViewset(viewsets.ModelViewSet):
    model = TravelProject
    queryset = TravelProject.objects.all()
    serializer_class = TravelProjectSerializer

    def perform_destroy(self, instance):
        if instance.places.filter(visited=True).exists():
            raise ValidationError("Cannot delete project with visited places")
        instance.delete()


class ProjectPlaceViewset(viewsets.ModelViewSet):
    serializer_class = ProjectPlaceSerializer

    def get_queryset(self):
        project_id = self.kwargs.get("project_id")
        return ProjectPlace.objects.filter(project_id=project_id)

    def perform_create(self, serializer):
        project_id = self.kwargs.get("project_id")
        serializer.save(project_id=project_id)