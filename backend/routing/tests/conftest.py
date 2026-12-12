import pytest
from django.core.cache import cache


@pytest.fixture(autouse=True)
def empty_cache_for_every_test():
    """Weather is cached between requests, so without this one test could feed another."""
    cache.clear()
    yield
    cache.clear()
