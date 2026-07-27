from rest_framework import serializers

from api.models import Article, Category, NewsSource


class IncomingArticleSerializer(serializers.Serializer):
    """Validates one article as n8n sends it.

    Category and source arrive as plain strings and are created on the
    fly, so adding a new feed in n8n never requires a Django change.
    """

    title = serializers.CharField(max_length=500)
    url = serializers.URLField(max_length=1000)
    guid = serializers.CharField(max_length=500, required=False, allow_blank=True, default='')
    description = serializers.CharField(required=False, allow_blank=True, default='')
    author = serializers.CharField(max_length=200, required=False, allow_blank=True, default='')
    image_url = serializers.URLField(max_length=1000, required=False, allow_blank=True, default='')
    published_at = serializers.DateTimeField(required=False, allow_null=True, default=None)
    category = serializers.SlugField(max_length=100)
    source_name = serializers.CharField(max_length=200)
    source_feed_url = serializers.URLField(max_length=500)

    def save_article(self):
        """Stores the validated article and returns it."""
        data = self.validated_data
        category, _ = Category.objects.get_or_create(
            slug=data['category'],
            defaults={'name': data['category'].replace('-', ' ').title()},
        )
        source, _ = NewsSource.objects.get_or_create(
            feed_url=data['source_feed_url'],
            defaults={'name': data['source_name']},
        )
        return Article.objects.create(
            title=data['title'],
            url=data['url'],
            guid=data['guid'],
            description=data['description'],
            author=data['author'],
            image_url=data['image_url'],
            published_at=data['published_at'],
            category=category,
            source=source,
        )
