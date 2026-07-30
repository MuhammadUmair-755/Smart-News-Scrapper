# Smart News Aggregator — API

Django REST backend for a news aggregator. An [n8n](https://n8n.io) workflow polls
RSS feeds and pushes article batches into a write-only ingestion endpoint; a public
read-only feed API serves them to the frontend.

```
RSS feeds → n8n (poll, clean, dedupe) → POST /api/ingest/articles/ → Postgres → GET /api/articles/
```

Two halves, deliberately separate:

- `api/ingestion/` — the write side. One endpoint, guarded by a shared `X-API-Key`.
- `api/news_feed/` — the read side. Read-only viewsets, no auth, filtered and paginated.

Categories and sources are created on the fly during ingestion, so adding a feed in
n8n never needs a Django change.

## Stack

Django 6 · DRF · Postgres 16 · django-filter · gunicorn + WhiteNoise · Docker Compose · Jenkins

## Models

| Model | Notable fields |
|---|---|
| `Category` | `name`, `slug` (auto-slugified) |
| `NewsSource` | `name`, `feed_url` (unique), `homepage_url`, `is_active` |
| `Article` | `title`, `url` (**unique** — the dedupe key), `guid`, `description`, `ai_summary`, `author`, `image_url`, `published_at`, `collected_at`, `category`, `source` |

`ai_summary` is null until a future summarization step fills it in; clients fall back
to `description`.

## API

Base path: `/api/`. Django admin at `/admin/`.

### `POST /api/ingest/articles/` — write side

Requires header `X-API-Key: <INGEST_API_KEY>`. Max **200** articles per request.

```json
{
  "articles": [
    {
      "title": "Some headline",
      "url": "https://example.com/story",
      "category": "tech",
      "source_name": "The Verge",
      "source_feed_url": "https://www.theverge.com/rss/index.xml",
      "guid": "optional",
      "description": "optional",
      "author": "optional",
      "image_url": "optional",
      "published_at": "2026-07-30T09:00:00Z"
    }
  ]
}
```

Required per article: `title`, `url`, `category` (slug), `source_name`, `source_feed_url`.

Response `200`:

```json
{ "received": 40, "created": 12, "skipped": 28, "errors": [] }
```

Duplicates (same `url`) count as `skipped`, never an error — **re-sending a batch is
always safe**. Per-article validation failures land in `errors` with their `index` and
don't block the rest of the batch. `400` only if the body isn't `{"articles": [...]}`
or the batch is too large; `403` on a bad key.

### `GET /api/articles/` — the feed

Newest first (`-published_at`). Paginated: 20 per page, `?page=`, `?page_size=` up to 100.

| Param | Example |
|---|---|
| `category` | `?category=tech` (category slug) |
| `source` | `?source=2` (source id) |
| `search` | `?search=nvidia` (title + description) |
| `ordering` | `?ordering=collected_at`, `?ordering=-published_at` |

```json
{
  "count": 231, "next": "...", "previous": null,
  "results": [
    {
      "id": 1, "title": "...", "url": "...", "description": "...",
      "ai_summary": null, "author": "", "image_url": "...",
      "published_at": "2026-07-30T09:00:00Z", "collected_at": "2026-07-30T09:05:11Z",
      "category": "tech", "category_name": "Tech", "source": "The Verge"
    }
  ]
}
```

`GET /api/articles/<id>/` returns a single article.

### `GET /api/categories/` — unpaginated

```json
[{ "id": 1, "name": "Tech", "slug": "tech", "article_count": 84 }]
```

### `GET /api/sources/` — unpaginated

```json
[{ "id": 1, "name": "The Verge", "homepage_url": "https://www.theverge.com", "is_active": true }]
```

Both also support `GET .../<id>/`.

## Running it

### Docker Compose (recommended)

```bash
cp .env.example .env        # then fill in SECRET_KEY and INGEST_API_KEY
docker volume create pg_data   # first time on a new machine only
docker compose up --build
```

API on `http://localhost:8000/api/`. Migrations run automatically from
`docker/entrypoint.sh`. The `pg_data` volume is external, so `docker compose down -v`
can't wipe scraped articles.

### Natively

```bash
python -m venv venv && source venv/Scripts/activate   # Scripts/ on Windows, bin/ elsewhere
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Needs a reachable Postgres at whatever `DATABASE_URL` in `.env` points to.

### Tests

```bash
python manage.py test
```

## Configuration

All in `.env` — see `.env.example` for the annotated list. Required: `SECRET_KEY`,
`DATABASE_URL`, `INGEST_API_KEY`. Also `DEBUG`, `ALLOWED_HOSTS`,
`CORS_ALLOWED_ORIGINS`, and the `POSTGRES_*` / `*_HOST_PORT` values Compose
interpolates.

Note: host port **5433** for the database by default, since a native Postgres service
often already owns 5432.

## Deployment

`Jenkinsfile` builds and tests the image on the Jenkins box, then ssh-es into the app
server and re-runs `docker compose` there — no registry. Health check hits
`/api/categories/`.
