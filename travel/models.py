from django.conf import settings
from django.db import models
from django.utils import timezone


class BaseModel(models.Model):
    class Meta:
        abstract = True
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class TravelProject(BaseModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="travel_projects",
        null=True,
        blank=True,
    )
    name = models.TextField(blank=False, null=False)
    description = models.TextField(blank=True)
    start_date = models.DateField(blank=True, null=True)

    class Meta:
        ordering = ("id",)


class ProjectPlace(BaseModel):
    project = models.ForeignKey(TravelProject, on_delete=models.CASCADE, related_name='places')
    artwork = models.ForeignKey("Artwork", on_delete=models.CASCADE, related_name="project_places")
    notes = models.TextField()
    visited = models.BooleanField(default=False)

    class Meta:
        unique_together = ('project', 'artwork')
        ordering = ("id",)


class Artwork(BaseModel):
    external_id = models.BigIntegerField(unique=True)
    title = models.TextField(blank=True)
    last_synced_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("external_id",)
