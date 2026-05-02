import django.db.models.deletion
from django.db import migrations, models


def link_project_places_to_artworks(apps, schema_editor):
    Artwork = apps.get_model("travel", "Artwork")
    ProjectPlace = apps.get_model("travel", "ProjectPlace")

    for project_place in ProjectPlace.objects.all().iterator():
        artwork, _ = Artwork.objects.get_or_create(
            external_id=project_place.external_id,
            defaults={
                "title": project_place.title,
                "last_synced_at": project_place.updated_at,
            },
        )
        if not artwork.title and project_place.title:
            artwork.title = project_place.title
            artwork.save(update_fields=["title"])

        project_place.artwork_id = artwork.id
        project_place.save(update_fields=["artwork"])


class Migration(migrations.Migration):

    dependencies = [
        ("travel", "0005_remove_artworkcache_data"),
    ]

    operations = [
        migrations.RenameModel(
            old_name="ArtworkCache",
            new_name="Artwork",
        ),
        migrations.AddField(
            model_name="projectplace",
            name="artwork",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="project_places",
                to="travel.artwork",
            ),
        ),
        migrations.RunPython(link_project_places_to_artworks, migrations.RunPython.noop),
        migrations.AlterUniqueTogether(
            name="projectplace",
            unique_together=set(),
        ),
        migrations.RemoveField(
            model_name="projectplace",
            name="external_id",
        ),
        migrations.RemoveField(
            model_name="projectplace",
            name="title",
        ),
        migrations.AlterField(
            model_name="projectplace",
            name="artwork",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="project_places",
                to="travel.artwork",
            ),
        ),
        migrations.AlterUniqueTogether(
            name="projectplace",
            unique_together={("project", "artwork")},
        ),
    ]
