# Travel Planner Assessment

A Django REST API for managing travel projects and the places a user wants to visit.

## Stack

- Python 3.14
- Django 6
- Django REST Framework
- SQLite
- `uv` for dependency management
- Docker / Docker Compose for local containerized run

## Features

- User registration, login, and logout
- Per-user project ownership
- Travel project CRUD
- Create a project with places in a single request
- Add places to an existing project
- Notes and visited status on project places
- Project completion derived from all places being visited
- Artwork lookup against the Art Institute of Chicago API
- Local artwork persistence with refresh TTL
- Pagination on list endpoints

## Authentication

The API supports both DRF `SessionAuthentication` and `BasicAuthentication`.

For Postman and CLI usage, use **Basic Authentication**.

- Username: your Django user username
- Password: your Django user password

Session login/logout endpoints exist, but they are not the recommended path for API clients.

## Postman

Import the collection from `Travel Planner.postman_collection.json` and environemnt from `localhost.postman_environment.json`.

Then register a user using auth/Register request. Then you will be able to test the API.

## Local setup

### 1. Install dependencies

```bash
uv sync
```

### 2. Apply migrations

```bash
uv run python manage.py migrate
```

### 3. Run the server

```bash
uv run python manage.py runserver
```

The API will be available at:

`http://127.0.0.1:8000`

## Docker

Build and run with Docker Compose:

```bash
docker compose up --build
```

The app will be available at:

`http://127.0.0.1:8000`

SQLite data is stored in the named Docker volume `sqlite_data`.

## Running tests

```bash
uv run python manage.py test
```

## Main endpoints

### Auth

- `POST /api/auth/register/`
- `POST /api/auth/login/`
- `POST /api/auth/logout/`

### Projects

- `GET /api/projects/`
- `POST /api/projects/`
- `GET /api/projects/{project_id}/`
- `PATCH /api/projects/{project_id}/`
- `DELETE /api/projects/{project_id}/`

### Project places

- `GET /api/projects/{project_id}/places/`
- `POST /api/projects/{project_id}/places/`
- `GET /api/projects/{project_id}/places/{place_id}/`
- `PATCH /api/projects/{project_id}/places/{place_id}/`
- `DELETE /api/projects/{project_id}/places/{place_id}/`

## Example request

Create a project using Basic Auth:

```bash
curl -u username:password \
  -X POST http://127.0.0.1:8000/api/projects/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Rome trip",
    "description": "Museums",
    "start_date": "2026-05-10",
    "places": [1, 2]
  }'
```

Add a place to an existing project:

```bash
curl -u username:password \
  -X POST http://127.0.0.1:8000/api/projects/1/places/ \
  -H "Content-Type: application/json" \
  -d '{
    "external_id": 3,
    "notes": "First stop",
    "visited": false
  }'
```

## Notes

- Project and place list endpoints are paginated.
- Projects cannot be deleted if any of their places are already marked as visited.
- A project can contain at most 10 places.
- Duplicate external artworks are not allowed within the same project.
- The Art Institute lookup result is persisted locally and refreshed based on `ARTIC_ARTWORK_REFRESH_TTL_SECONDS`.
- The requirement text is slightly ambiguous about whether a project must always start with at least one place; this implementation allows creating a project first and adding places later.
- Initially, started by hands, but ended up using Codex AI integration. Feels bad, as I couldn't review everything properly due to the time constraint.