import base64
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APITransactionTestCase

from . import services
from .models import Artwork, ProjectPlace, TravelProject

User = get_user_model()


class MockArticResponse:
    def __init__(self, status_code, data):
        self.status_code = status_code
        self._data = data

    def json(self):
        return {"data": self._data}


@override_settings(ALLOWED_HOSTS=["testserver", "localhost"])
class TravelApiTests(APITransactionTestCase):
    def setUp(self):
        self.available_ids = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11}
        self.user = User.objects.create_user(username="alice", password="password123")
        self.other_user = User.objects.create_user(username="bob", password="password123")
        self.requests_get_patcher = patch(
            "travel.services.requests.get",
            side_effect=self.mock_artic_api,
        )
        self.requests_get_patcher.start()
        self.addCleanup(self.requests_get_patcher.stop)
        credentials = base64.b64encode(b"alice:password123").decode()
        self.client.credentials(HTTP_AUTHORIZATION=f"Basic {credentials}")

    def mock_artic_api(self, url, timeout=5):
        parsed_url = urlparse(url)
        ids = parse_qs(parsed_url.query).get("ids")

        if ids:
            requested_ids = [int(value) for value in ids[0].split(",") if value]
            data = [
                {"id": external_id, "title": f"Artwork {external_id}"}
                for external_id in requested_ids
                if external_id in self.available_ids
            ]
            return MockArticResponse(status.HTTP_200_OK, data)

        external_id = int(parsed_url.path.rstrip("/").split("/")[-1])
        if external_id not in self.available_ids:
            return MockArticResponse(status.HTTP_404_NOT_FOUND, {})

        return MockArticResponse(
            status.HTTP_200_OK,
            {"id": external_id, "title": f"Artwork {external_id}"},
        )

    def create_project(self, **kwargs):
        payload = {
            "name": "Rome trip",
            "description": "Museums",
            "start_date": "2026-05-10",
        }
        payload.update(kwargs)
        return self.client.post("/api/projects/", payload, format="json")

    def test_create_project_allows_optional_description_and_start_date(self):
        response = self.client.post("/api/projects/", {"name": "Simple trip"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Simple trip")
        self.assertEqual(response.data["description"], "")
        self.assertIsNone(response.data["start_date"])
        self.assertEqual(TravelProject.objects.get(pk=response.data["id"]).owner, self.user)

    def test_create_project_with_places_in_single_request(self):
        response = self.create_project(places=[1, 2])

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        project = TravelProject.objects.get(pk=response.data["id"])
        self.assertEqual(Artwork.objects.count(), 2)
        self.assertEqual(project.places.count(), 2)
        self.assertCountEqual(
            list(project.places.values_list("artwork__external_id", flat=True)),
            [1, 2],
        )

    def test_create_project_with_invalid_place_rolls_back(self):
        response = self.create_project(places=[1, 999])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(TravelProject.objects.count(), 0)
        self.assertEqual(ProjectPlace.objects.count(), 0)

    def test_create_project_rejects_duplicate_places_in_request(self):
        response = self.create_project(places=[1, 1])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(TravelProject.objects.count(), 0)
        self.assertEqual(ProjectPlace.objects.count(), 0)

    def test_create_project_rejects_more_than_ten_places(self):
        response = self.create_project(places=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11])

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(TravelProject.objects.count(), 0)
        self.assertEqual(ProjectPlace.objects.count(), 0)

    def test_add_place_list_places_and_get_single_place(self):
        project = TravelProject.objects.create(
            owner=self.user,
            name="Rome",
            description="",
            start_date=None,
        )
        artwork = Artwork.objects.create(external_id=1, title="Artwork 1")

        create_response = self.client.post(
            f"/api/projects/{project.pk}/places/",
            {"external_id": 1, "notes": "First stop", "visited": False},
            format="json",
        )
        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)

        list_response = self.client.get(f"/api/projects/{project.pk}/places/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data["count"], 1)
        self.assertEqual(list_response.data["results"][0]["external_id"], 1)

        place_id = create_response.data["id"]
        detail_response = self.client.get(f"/api/projects/{project.pk}/places/{place_id}/")
        self.assertEqual(detail_response.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_response.data["notes"], "First stop")
        self.assertEqual(detail_response.data["title"], artwork.title)

    def test_add_place_rejects_duplicate_external_id(self):
        project = TravelProject.objects.create(
            owner=self.user,
            name="Rome",
            description="",
            start_date=None,
        )
        artwork = Artwork.objects.create(external_id=1, title="Artwork 1")
        ProjectPlace.objects.create(project=project, artwork=artwork, notes="")

        response = self.client.post(
            f"/api/projects/{project.pk}/places/",
            {"external_id": 1, "notes": "Duplicate", "visited": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(project.places.count(), 1)

    def test_add_place_rejects_when_project_already_has_ten_places(self):
        project = TravelProject.objects.create(
            owner=self.user,
            name="Rome",
            description="",
            start_date=None,
        )
        for external_id in range(1, 11):
            artwork = Artwork.objects.create(external_id=external_id, title=f"Artwork {external_id}")
            ProjectPlace.objects.create(
                project=project,
                artwork=artwork,
                notes="",
            )

        response = self.client.post(
            f"/api/projects/{project.pk}/places/",
            {"external_id": 11, "notes": "Too many", "visited": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(project.places.count(), 10)

    def test_update_place_marks_project_completed_when_all_places_are_visited(self):
        project = TravelProject.objects.create(
            owner=self.user,
            name="Rome",
            description="",
            start_date=None,
        )
        first_artwork = Artwork.objects.create(external_id=1, title="Artwork 1")
        second_artwork = Artwork.objects.create(external_id=2, title="Artwork 2")
        first_place = ProjectPlace.objects.create(
            project=project,
            artwork=first_artwork,
            notes="A",
            visited=False,
        )
        second_place = ProjectPlace.objects.create(
            project=project,
            artwork=second_artwork,
            notes="B",
            visited=False,
        )

        first_response = self.client.patch(
            f"/api/projects/{project.pk}/places/{first_place.pk}/",
            {"visited": True, "notes": "Done"},
            format="json",
        )
        self.assertEqual(first_response.status_code, status.HTTP_200_OK)

        project_response = self.client.get(f"/api/projects/{project.pk}/")
        self.assertEqual(project_response.status_code, status.HTTP_200_OK)
        self.assertFalse(project_response.data["is_completed"])

        second_response = self.client.patch(
            f"/api/projects/{project.pk}/places/{second_place.pk}/",
            {"visited": True},
            format="json",
        )
        self.assertEqual(second_response.status_code, status.HTTP_200_OK)

        project_response = self.client.get(f"/api/projects/{project.pk}/")
        self.assertEqual(project_response.status_code, status.HTTP_200_OK)
        self.assertTrue(project_response.data["is_completed"])

    def test_update_place_rejects_external_id_change(self):
        project = TravelProject.objects.create(
            owner=self.user,
            name="Rome",
            description="",
            start_date=None,
        )
        artwork = Artwork.objects.create(external_id=1, title="Artwork 1")
        place = ProjectPlace.objects.create(
            project=project,
            artwork=artwork,
            notes="A",
            visited=False,
        )

        response = self.client.patch(
            f"/api/projects/{project.pk}/places/{place.pk}/",
            {"external_id": 2},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        place.refresh_from_db()
        self.assertEqual(place.artwork.external_id, 1)

    def test_delete_project_is_blocked_when_any_place_is_visited(self):
        project = TravelProject.objects.create(
            owner=self.user,
            name="Rome",
            description="",
            start_date=None,
        )
        artwork = Artwork.objects.create(external_id=1, title="Artwork 1")
        ProjectPlace.objects.create(
            project=project,
            artwork=artwork,
            notes="Visited",
            visited=True,
        )

        response = self.client.delete(f"/api/projects/{project.pk}/")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(TravelProject.objects.filter(pk=project.pk).exists())

    def test_delete_project_succeeds_when_no_places_are_visited(self):
        project = TravelProject.objects.create(
            owner=self.user,
            name="Rome",
            description="",
            start_date=None,
        )
        artwork = Artwork.objects.create(external_id=1, title="Artwork 1")
        ProjectPlace.objects.create(
            project=project,
            artwork=artwork,
            notes="Planned",
            visited=False,
        )

        response = self.client.delete(f"/api/projects/{project.pk}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(TravelProject.objects.filter(pk=project.pk).exists())

    def test_project_endpoints_require_authentication(self):
        self.client.credentials()

        response = self.client.get("/api/projects/")

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_projects_are_scoped_to_authenticated_user(self):
        own_project = TravelProject.objects.create(
            owner=self.user,
            name="Mine",
            description="",
            start_date=None,
        )
        other_project = TravelProject.objects.create(
            owner=self.other_user,
            name="Theirs",
            description="",
            start_date=None,
        )

        list_response = self.client.get("/api/projects/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(list_response.data["count"], 1)
        self.assertEqual(list_response.data["results"][0]["id"], own_project.pk)

        detail_response = self.client.get(f"/api/projects/{other_project.pk}/")
        self.assertEqual(detail_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_project_places_are_scoped_to_authenticated_user(self):
        other_project = TravelProject.objects.create(
            owner=self.other_user,
            name="Theirs",
            description="",
            start_date=None,
        )
        artwork = Artwork.objects.create(external_id=1, title="Artwork 1")
        place = ProjectPlace.objects.create(
            project=other_project,
            artwork=artwork,
            notes="Hidden",
            visited=False,
        )

        response = self.client.get(f"/api/projects/{other_project.pk}/places/{place.pk}/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ArtworkServiceTests(TestCase):
    def test_get_artwork_uses_stored_artwork_without_fetching_api(self):
        stored_artwork = Artwork.objects.create(
            external_id=1,
            title="Cached artwork",
        )

        with patch("travel.services._fetch_artworks") as fetch_artworks:
            artwork = services.get_artwork(1)

        fetch_artworks.assert_not_called()
        self.assertEqual(artwork.pk, stored_artwork.pk)
        self.assertEqual(artwork.title, "Cached artwork")

    @override_settings(ARTIC_ARTWORK_REFRESH_TTL_SECONDS=0)
    def test_get_artwork_refreshes_stale_artwork_when_remote_data_changes(self):
        stored_artwork = Artwork.objects.create(
            external_id=1,
            title="Old title",
        )
        project = TravelProject.objects.create(name="Rome", description="", start_date=None)
        project_place = ProjectPlace.objects.create(
            project=project,
            artwork=stored_artwork,
            notes="",
        )

        with patch(
            "travel.services._fetch_artworks",
            return_value={1: {"id": 1, "title": "Fresh title"}},
        ):
            artwork = services.get_artwork(1)

        stored_artwork.refresh_from_db()
        project_place.refresh_from_db()
        self.assertEqual(artwork.title, "Fresh title")
        self.assertEqual(stored_artwork.title, "Fresh title")
        self.assertEqual(project_place.artwork.title, "Fresh title")

    @override_settings(ARTIC_ARTWORK_REFRESH_TTL_SECONDS=0)
    def test_get_artwork_keeps_stale_artwork_when_remote_item_is_missing(self):
        stored_artwork = Artwork.objects.create(
            external_id=1,
            title="Old title",
        )

        with patch("travel.services._fetch_artworks", return_value={}):
            artwork = services.get_artwork(1)

        stored_artwork.refresh_from_db()
        self.assertEqual(artwork.title, "Old title")
        self.assertEqual(stored_artwork.title, "Old title")
