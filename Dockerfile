# syntax=docker/dockerfile:1

ARG PYTHON_VERSION=3.13

# --- builder ---------------------------------------------------------------
# Dependencies land in their own virtualenv so the runtime stage can copy one
# self-contained directory and leave pip, its cache and the build tooling here.
FROM python:${PYTHON_VERSION}-slim AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /app

# Only requirements.txt, so this layer is reused on every source-only change.
# psycopg2-binary ships its own libpq, so no compiler or libpq-dev is needed.
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# --- runtime ---------------------------------------------------------------
FROM python:${PYTHON_VERSION}-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Non-root: nothing here needs to write outside /app.
RUN groupadd --system django \
    && useradd --system --gid django --home-dir /app --shell /usr/sbin/nologin django

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY --chown=django:django . .

# Static files never change after the build, so collect them now rather than on
# every container start. settings.py requires these three variables at import
# time; the values are throwaway and none of them affect the collected output.
# The real ones arrive from the environment at runtime.
RUN SECRET_KEY=build-time-only \
    INGEST_API_KEY=build-time-only \
    DATABASE_URL=postgres://collectstatic:unused@127.0.0.1:5432/unused \
    python manage.py collectstatic --noinput --clear \
    && chown -R django:django /app/staticfiles

RUN chmod +x /app/docker/entrypoint.sh

USER django

EXPOSE 8000

# Hits a real DRF route, so an unhealthy database shows up as an unhealthy web
# container instead of a 500 nobody notices.
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/categories/', timeout=4)" \
    || exit 1

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
