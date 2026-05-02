from django.db import IntegrityError, transaction
from rest_framework import serializers

from .models import ProjectPlace
from .models import TravelProject
from . import services


class ProjectPlaceSerializer(serializers.ModelSerializer):
    external_id = serializers.IntegerField(required=True, write_only=True)
    title = serializers.CharField(source="artwork.title", read_only=True)

    class Meta:
        model = ProjectPlace
        fields = ["id", "external_id", "title", "notes", "visited"]
        read_only_fields = ["title"]

    def validate(self, attrs):
        # block update of external_id
        if self.instance and "external_id" in attrs:
            raise serializers.ValidationError({
                "external_id": "Cannot be updated"
            })

        project = self.context["view"].get_project()

        # --- 1. Max 10 places ---
        if self.instance is None:  # only on create
            if project.places.count() >= 10:
                raise serializers.ValidationError("Max 10 places per project")

        return attrs

    def create(self, validated_data):
        project_id = self.context["view"].kwargs["project_id"]
        external_id = validated_data.pop("external_id")

        try:
            artwork = services.get_artwork(external_id)
        except services.ArtworkNotFoundError:
            raise serializers.ValidationError("Place not found in external API")
        except services.ArtworkLookupError as exc:
            raise serializers.ValidationError(str(exc))

        # ensure no duplication of keys
        validated_data.pop("project", None)
        validated_data.pop("project_id", None)

        try:
            return ProjectPlace.objects.create(
                project_id=project_id,
                artwork=artwork,
                **validated_data
            )
        except IntegrityError:
            # I would rather catch a specific constraint...
            raise serializers.ValidationError("Place already added to project")

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation["external_id"] = instance.artwork.external_id
        return representation


class TravelProjectSerializer(serializers.ModelSerializer):
    places = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_empty=True,
        write_only=True,
    )
    is_completed = serializers.SerializerMethodField()

    class Meta:
        model = TravelProject
        fields = ["id", "name", "description", "start_date", "places", "is_completed"]
        read_only_fields = ["is_completed"]
        extra_kwargs = {
            "description": {"required": False, "allow_blank": True},
            "start_date": {"required": False, "allow_null": True},
        }

    def get_is_completed(self, obj):
        places = obj.places.all()
        return places.exists() and all(p.visited for p in places)

    def create(self, validated_data):
        external_ids = validated_data.pop("places", [])

        if len(external_ids) > 10:
            raise serializers.ValidationError("Max 10 places per project")

        if len(set(external_ids)) != len(external_ids):
            raise serializers.ValidationError("Duplicate places in request")

        artworks = {}

        if external_ids:
            try:
                artworks = services.get_artworks(external_ids)
            except services.ArtworkNotFoundError as exc:
                raise serializers.ValidationError(f"Invalid IDs: {exc.external_ids}")
            except services.ArtworkLookupError as exc:
                raise serializers.ValidationError(str(exc))

        with transaction.atomic():
            project = TravelProject.objects.create(**validated_data)

            if artworks:
                ProjectPlace.objects.bulk_create([
                    ProjectPlace(project=project, artwork=artworks[i])
                    for i in external_ids
                ])

        return project
