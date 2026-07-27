from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    """A news section like Tech, Sports, or Business."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)

    class Meta:
        verbose_name_plural = 'categories'
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class NewsSource(models.Model):
    """A publisher we pull articles from, e.g. "The Verge"."""

    name = models.CharField(max_length=200, unique=True)
    feed_url = models.URLField(max_length=500, unique=True)
    homepage_url = models.URLField(max_length=500, blank=True)
    # Lets us pause a dead or noisy feed without deleting its articles.
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Article(models.Model):
    """One news story collected from an RSS feed."""

    title = models.CharField(max_length=500)
    # Canonical link, tracking params already stripped by n8n.
    # Unique so the same story can never be stored twice.
    url = models.URLField(max_length=1000, unique=True)
    # Raw RSS <guid>, kept for diagnostics only — feeds use it too
    # inconsistently to trust as the duplicate check.
    guid = models.CharField(max_length=500, blank=True, default='', db_index=True)
    description = models.TextField(blank=True)
    # Stays empty until the future AI summarization feature fills it in;
    # readers fall back to description meanwhile.
    ai_summary = models.TextField(null=True, blank=True)
    author = models.CharField(max_length=200, blank=True)
    image_url = models.URLField(max_length=1000, blank=True)
    published_at = models.DateTimeField(null=True, db_index=True)
    collected_at = models.DateTimeField(auto_now_add=True)

    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name='articles'
    )
    source = models.ForeignKey(
        NewsSource, on_delete=models.SET_NULL, null=True, related_name='articles'
    )

    class Meta:
        ordering = ['-published_at', '-collected_at']
        indexes = [
            # Serves the main feed query: newest articles of one category.
            models.Index(fields=['category', '-published_at']),
        ]

    def __str__(self):
        return self.title
