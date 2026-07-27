import django_filters

from api.models import Article


class ArticleFilter(django_filters.FilterSet):
    """Query params the feed understands, e.g. ?category=tech&source=2."""

    category = django_filters.CharFilter(field_name='category__slug')
    source = django_filters.NumberFilter(field_name='source_id')

    class Meta:
        model = Article
        fields = ['category', 'source']
