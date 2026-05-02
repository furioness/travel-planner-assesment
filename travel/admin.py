from django.contrib import admin
from .models import TravelProject, ProjectPlace


@admin.register(TravelProject)
class TravelProjectAdmin(admin.ModelAdmin):
    pass


@admin.register(ProjectPlace)
class ProjectPlaceAdmin(admin.ModelAdmin):
    pass
