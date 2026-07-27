from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.ingestion.security import HasIngestApiKey
from api.ingestion.serializers import IncomingArticleSerializer

# Safety cap so one request can't be abused to flood the database.
MAX_ARTICLES_PER_BATCH = 200


class ArticleIngestView(APIView):
    """Receives a batch of articles from n8n and stores the new ones.

    Duplicates are expected on every run (feeds mostly repeat) — they
    are counted as skipped, never treated as an error. Re-sending the
    same batch is always safe.
    """

    permission_classes = [HasIngestApiKey]

    def post(self, request):
        articles = request.data.get('articles')
        if not isinstance(articles, list):
            return Response(
                {'detail': 'Body must be {"articles": [...]}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(articles) > MAX_ARTICLES_PER_BATCH:
            return Response(
                {'detail': f'Batch too large, max {MAX_ARTICLES_PER_BATCH} articles.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        created, skipped, errors = 0, 0, []
        for index, raw_article in enumerate(articles):
            serializer = IncomingArticleSerializer(data=raw_article)
            if not serializer.is_valid():
                errors.append({
                    'index': index,
                    'url': raw_article.get('url', '') if isinstance(raw_article, dict) else '',
                    'detail': serializer.errors,
                })
                continue
            try:
                # Each article gets its own transaction so one duplicate
                # doesn't roll back the rest of the batch.
                with transaction.atomic():
                    serializer.save_article()
                created += 1
            except IntegrityError:
                skipped += 1

        return Response({
            'received': len(articles),
            'created': created,
            'skipped': skipped,
            'errors': errors,
        })
