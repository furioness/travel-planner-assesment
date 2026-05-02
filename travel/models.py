from django.conf import settings
from django.db import models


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
    external_id = models.BigIntegerField()
    title = models.TextField()  # as a cache
    notes = models.TextField()
    visited = models.BooleanField(default=False)

    class Meta:
        unique_together = ('project', 'external_id')
        ordering = ("id",)
