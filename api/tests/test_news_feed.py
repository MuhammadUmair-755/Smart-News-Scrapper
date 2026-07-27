from django.utils import timezone
from rest_framework.test import APITestCase

from api.models import Article, Category, NewsSource


class NewsFeedApiTests(APITestCase):

    @classmethod
    def setUpTestData(cls):
        tech = Category.objects.create(name='Tech')
        sports = Category.objects.create(name='Sports')
        source = NewsSource.objects.create(
            name='Example Feed', feed_url='https://example.com/rss'
        )
        now = timezone.now()
        for i in range(25):
            Article.objects.create(
                title=f'Tech story {i}',
                url=f'https://example.com/tech/{i}',
                category=tech,
                source=source,
                published_at=now,
            )
        Article.objects.create(
            title='Championship final tonight',
            url='https://example.com/sports/final',
            category=sports,
            source=source,
            published_at=now,
        )

    def test_feed_is_paginated(self):
        response = self.client.get('/api/articles/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 26)
        self.assertEqual(len(response.data['results']), 20)
        self.assertIsNotNone(response.data['next'])

    def test_filter_by_category_slug(self):
        response = self.client.get('/api/articles/?category=sports')
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['category'], 'sports')

    def test_search_matches_title(self):
        response = self.client.get('/api/articles/?search=championship')
        self.assertEqual(response.data['count'], 1)

    def test_categories_include_article_count(self):
        response = self.client.get('/api/categories/')
        counts = {c['slug']: c['article_count'] for c in response.data}
        self.assertEqual(counts['tech'], 25)
        self.assertEqual(counts['sports'], 1)

    def test_feed_is_read_only(self):
        response = self.client.post('/api/articles/', {})
        self.assertEqual(response.status_code, 405)
