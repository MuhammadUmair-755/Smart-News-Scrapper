import hmac

from django.conf import settings
from rest_framework.permissions import BasePermission


class HasIngestApiKey(BasePermission):
    """Only lets in requests carrying the shared X-API-Key secret.

    n8n is the single trusted client of the ingestion endpoint, so a
    static key is enough — no user accounts or tokens needed.
    """

    message = 'Missing or invalid X-API-Key header.'

    def has_permission(self, request, view):
        provided_key = request.headers.get('X-API-Key', '')
        expected_key = settings.INGEST_API_KEY
        # Constant-time comparison so the key can't be guessed
        # character by character through timing differences.
        return hmac.compare_digest(provided_key, expected_key)
