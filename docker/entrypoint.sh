#!/bin/sh
# Runs before whatever CMD (or `docker compose run` argument) was given.
set -e

# Compose gates startup on the database healthcheck, but a container that has
# just adopted an existing data directory can still refuse connections for a
# moment while Postgres finishes recovery. Retrying here turns that race into a
# few seconds of waiting instead of a crash loop.
attempt=1
until python manage.py migrate --noinput; do
    if [ "$attempt" -ge 10 ]; then
        echo "entrypoint: migrations still failing after $attempt attempts, giving up" >&2
        exit 1
    fi
    echo "entrypoint: database not ready, retrying migrate ($attempt/10)" >&2
    attempt=$((attempt + 1))
    sleep 3
done

exec "$@"
