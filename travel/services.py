import requests
from django.conf import settings
from django.utils import timezone

from .models import Artwork


class ArtworkLookupError(Exception):
    pass


class ArtworkNotFoundError(ArtworkLookupError):
    def __init__(self, external_ids):
        self.external_ids = list(external_ids)
        super().__init__(f"Artwork not found for IDs: {self.external_ids}")


def get_artwork(external_id):
    return get_artworks([external_id])[external_id]


def get_artworks(external_ids):
    if not external_ids:
        return {}

    stored_artworks = Artwork.objects.filter(external_id__in=external_ids)
    artworks_by_id = {artwork.external_id: artwork for artwork in stored_artworks}

    missing_ids = [external_id for external_id in external_ids if external_id not in artworks_by_id]
    stale_ids = [
        external_id
        for external_id in external_ids
        if external_id in artworks_by_id and _is_stale(artworks_by_id[external_id])
    ]

    ids_to_refresh = missing_ids + stale_ids
    fresh_by_id = {}

    if ids_to_refresh:
        try:
            fresh_by_id = _fetch_artworks(ids_to_refresh)
        except ArtworkLookupError:
            if missing_ids:
                raise

        missing_from_api = []

        for external_id in missing_ids:
            payload = fresh_by_id.get(external_id)
            if payload is None:
                missing_from_api.append(external_id)
                continue
            artworks_by_id[external_id] = _create_artwork(external_id, payload)

        if missing_from_api:
            raise ArtworkNotFoundError(missing_from_api)

        for external_id in stale_ids:
            payload = fresh_by_id.get(external_id)
            if payload is None:
                continue
            artworks_by_id[external_id] = _update_artwork(artworks_by_id[external_id], payload)

    return {external_id: artworks_by_id[external_id] for external_id in external_ids}


def _fetch_artworks(external_ids):
    ids_param = ",".join(map(str, external_ids))
    url = f"https://api.artic.edu/api/v1/artworks/?ids={ids_param}"

    try:
        response = requests.get(url, timeout=settings.ARTIC_API_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise ArtworkLookupError("External API request failed") from exc

    if response.status_code != 200:
        raise ArtworkLookupError("Failed to fetch places")

    data = response.json().get("data", [])
    return {item["id"]: item for item in data}


def _is_stale(artwork):
    age = timezone.now() - artwork.last_synced_at
    return age.total_seconds() >= settings.ARTIC_ARTWORK_REFRESH_TTL_SECONDS


def _create_artwork(external_id, payload):
    return Artwork.objects.create(
        external_id=external_id,
        title=payload.get("title", ""),
        last_synced_at=timezone.now(),
    )


def _update_artwork(artwork, payload):
    artwork.title = payload.get("title", "")
    artwork.last_synced_at = timezone.now()
    artwork.save(update_fields=["title", "last_synced_at", "updated_at"])
    return artwork
