from rest_framework.pagination import PageNumberPagination


class NewsFeedPagination(PageNumberPagination):
    """20 articles per page; clients may ask for up to 100 via ?page_size=."""

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
