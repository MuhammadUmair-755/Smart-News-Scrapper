from rest_framework import serializers

from api.models import Article, Category, NewsSource


class CategorySerializer(serializers.ModelSerializer):
    # How many articles sit in this category — handy for nav badges.
    article_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'article_count']


class NewsSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsSource
        fields = ['id', 'name', 'homepage_url', 'is_active']


class ArticleSerializer(serializers.ModelSerializer):
    """An article as the frontend sees it, with readable category and source."""

    category = serializers.SlugRelatedField(slug_field='slug', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    source = serializers.CharField(source='source.name', read_only=True, default=None)

    class Meta:
        model = Article
        fields = [
            'id', 'title', 'url', 'description', 'ai_summary', 'author',
            'image_url', 'published_at', 'collected_at',
            'category', 'category_name', 'source',
        ]
