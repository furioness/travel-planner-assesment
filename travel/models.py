from django.db import models


class BaseModel(models.Model):
    class Meta:
        abstract = True
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class TravelProject(BaseModel):
    name = models.TextField(blank=False, null=False)
    description = models.TextField()
    start_date = models.DateField()
    description = models.TextField(blank=True)
    start_date = models.DateField(blank=True, null=True)



class ProjectPlace(BaseModel):
    project = models.ForeignKey(TravelProject, on_delete=models.CASCADE, related_name='places')
    external_id = models.BigIntegerField()
    title = models.TextField()  # as a cache
    notes = models.TextField()
    visited = models.BooleanField(default=False)

    class Meta:
        unique_together = ('project', 'external_id')
        # TODO: max 10 places per project
        # TODO: restrict deletion if any visited per project

