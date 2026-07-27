from django.urls import path
from rest_framework.routers import DefaultRouter

from api.ingestion.views import ArticleIngestView
from api.news_feed.views import ArticleViewSet, CategoryViewSet, NewsSourceViewSet

router = DefaultRouter()
router.register('articles', ArticleViewSet, basename='article')
router.register('categories', CategoryViewSet, basename='category')
router.register('sources', NewsSourceViewSet, basename='source')

urlpatterns = [
    # Write side: n8n pushes article batches here.
    path('ingest/articles/', ArticleIngestView.as_view(), name='article-ingest'),
    # Read side: the public news feed.
    *router.urls,
]
