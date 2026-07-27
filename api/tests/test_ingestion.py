from django.test import override_settings
from rest_framework.test import APITestCase

from api.models import Article, Category, NewsSource

INGEST_URL = '/api/ingest/articles/'
TEST_KEY = 'test-ingest-key'


def sample_article(**overrides):
    """A valid incoming article; override any field per test."""
    article = {
        'title': 'Big Tech News',
        'url': 'https://example.com/big-tech-news',
        'description': 'Something happened.',
        'published_at': '2026-07-24T10:00:00Z',
        'category': 'tech',
        'source_name': 'Example Feed',
        'source_feed_url': 'https://example.com/rss',
    }
    article.update(overrides)
    return article


@override_settings(INGEST_API_KEY=TEST_KEY)
class IngestionApiTests(APITestCase):

    def push(self, articles, key=TEST_KEY):
        headers = {'HTTP_X_API_KEY': key} if key else {}
        return self.client.post(
            INGEST_URL, {'articles': articles}, format='json', **headers
        )

    def test_rejects_missing_or_wrong_api_key(self):
        no_key = self.push([sample_article()], key=None)
        wrong_key = self.push([sample_article()], key='wrong')
        self.assertEqual(no_key.status_code, 403)
        self.assertEqual(wrong_key.status_code, 403)
        self.assertEqual(Article.objects.count(), 0)

    def test_creates_article_with_category_and_source(self):
        response = self.push([sample_article()])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['created'], 1)
        article = Article.objects.get()
        self.assertEqual(article.category.slug, 'tech')
        self.assertEqual(article.category.name, 'Tech')
        self.assertEqual(article.source.name, 'Example Feed')

    def test_duplicate_url_is_skipped_not_an_error(self):
        first = self.push([sample_article()])
        second = self.push([sample_article()])
        self.assertEqual(first.data['created'], 1)
        self.assertEqual(second.data['created'], 0)
        self.assertEqual(second.data['skipped'], 1)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(Article.objects.count(), 1)

    def test_invalid_item_reported_but_valid_ones_still_saved(self):
        bad = sample_article(url='not-a-url')
        good = sample_article(url='https://example.com/other-story')
        response = self.push([bad, good])
        self.assertEqual(response.data['created'], 1)
        self.assertEqual(len(response.data['errors']), 1)
        self.assertEqual(response.data['errors'][0]['index'], 0)

    def test_existing_category_and_source_are_reused(self):
        self.push([sample_article()])
        self.push([sample_article(url='https://example.com/second-story')])
        self.assertEqual(Category.objects.count(), 1)
        self.assertEqual(NewsSource.objects.count(), 1)

    def test_rejects_malformed_body_and_oversized_batch(self):
        malformed = self.client.post(
            INGEST_URL, {'wrong': 'shape'}, format='json', HTTP_X_API_KEY=TEST_KEY
        )
        oversized = self.push(
            [sample_article(url=f'https://example.com/{i}') for i in range(201)]
        )
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(oversized.status_code, 400)
