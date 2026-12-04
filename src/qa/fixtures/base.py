"""Base fixtures for both APIs, available to every test.

Loaded as a pytest plugin through the entry point in pyproject.toml ([project.entry-points.pytest11]),
so tests use them without importing anything: the Python version of your base `test.extend()`.
"""
from collections.abc import Callable, Iterator

import pytest

from qa.api import ExternalApi, InternalApi
from qa.utils.config import Settings, get_settings


@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


@pytest.fixture(scope="session")
def internal_api(settings: Settings) -> Iterator[InternalApi]:
    """One back-office client for the whole run. It holds no per-test state, so sharing is safe."""
    with InternalApi(settings.admin_url, api_key=settings.admin_api_key, timeout=settings.http_timeout) as api:
        yield api


@pytest.fixture
def external_api(settings: Settings) -> Iterator[ExternalApi]:
    """A new customer-facing client per test. It gets its own guest session on first use."""
    with ExternalApi(settings.store_url, timeout=settings.http_timeout) as api:
        yield api


@pytest.fixture
def external_api_factory(settings: Settings) -> Iterator[Callable[[], ExternalApi]]:
    """For tests that need several customers at once (like browser.newContext() in Playwright).
    Every client it makes is closed after the test."""
    clients: list[ExternalApi] = []

    def make() -> ExternalApi:
        clients.append(ExternalApi(settings.store_url, timeout=settings.http_timeout))
        return clients[-1]

    yield make
    for client in clients:
        client.close()
