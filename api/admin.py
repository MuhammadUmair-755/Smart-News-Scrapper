from django.contrib import admin

from api.models import Article, Category, NewsSource


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ['name']}


@admin.register(NewsSource)
class NewsSourceAdmin(admin.ModelAdmin):
    list_display = ['name', 'feed_url', 'is_active']
    list_filter = ['is_active']


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'source', 'published_at', 'collected_at']
    list_filter = ['category', 'source']
    search_fields = ['title', 'description']
    date_hierarchy = 'published_at'
