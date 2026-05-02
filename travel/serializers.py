import requests
from django.db import IntegrityError, transaction
from rest_framework import serializers

from .models import ProjectPlace
from .models import TravelProject


class ProjectPlaceSerializer(serializers.ModelSerializer):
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

        external_id = validated_data["external_id"]

        # --- 3. External API validation ---
        url = f"https://api.artic.edu/api/v1/artworks/{external_id}"

        try:
            response = requests.get(url, timeout=5)
        except requests.RequestException:
            raise serializers.ValidationError("External API request failed")

        if response.status_code != 200:
            raise serializers.ValidationError("Place not found in external API")

        data = response.json()["data"]

        # minimal caching
        validated_data["title"] = data.get("title", "")

        # ensure no duplication of keys
        validated_data.pop("project", None)
        validated_data.pop("project_id", None)

        try:
            return ProjectPlace.objects.create(
                project_id=project_id,
                **validated_data
            )
        except IntegrityError:
            # I would rather catch a specific constraint...
            raise serializers.ValidationError("Place already added to project")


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

        places_to_title = {}

        if external_ids:
            ids_param = ",".join(map(str, external_ids))
            url = f"https://api.artic.edu/api/v1/artworks/?ids={ids_param}"

            try:
                response = requests.get(url, timeout=5)
            except requests.RequestException:
                raise serializers.ValidationError("External API request failed")

            if response.status_code != 200:
                raise serializers.ValidationError("Failed to fetch places")

            data = response.json().get("data", [])
            api_map = {item["id"]: item for item in data}

            missing = set(external_ids) - set(api_map.keys())
            if missing:
                raise serializers.ValidationError(f"Invalid IDs: {list(missing)}")

            places_to_title = {
                i: api_map[i].get("title", "")
                for i in external_ids
            }

        with transaction.atomic():
            project = TravelProject.objects.create(**validated_data)

            if places_to_title:
                ProjectPlace.objects.bulk_create([
                    ProjectPlace(project=project, external_id=i, title=t)
                    for i, t in places_to_title.items()
                ])

        return project
