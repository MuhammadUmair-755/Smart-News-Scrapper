from django.db.models import Count
from rest_framework import viewsets

from api.models import Article, Category, NewsSource
from api.news_feed.filters import ArticleFilter
from api.news_feed.serializers import (
    ArticleSerializer,
    CategorySerializer,
    NewsSourceSerializer,
)


class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    """The news feed: newest first, filterable by category, searchable."""

    # select_related keeps the list to one query instead of one per article.
    queryset = Article.objects.select_related('category', 'source')
    serializer_class = ArticleSerializer
    filterset_class = ArticleFilter
    search_fields = ['title', 'description']
    ordering_fields = ['published_at', 'collected_at']
    ordering = ['-published_at']


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.annotate(article_count=Count('articles'))
    serializer_class = CategorySerializer
    pagination_class = None


class NewsSourceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = NewsSource.objects.all()
    serializer_class = NewsSourceSerializer
    pagination_class = None
