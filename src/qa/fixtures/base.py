"""Base fixtures, available to every test.

Loaded as a pytest plugin through the entry point in pyproject.toml ([project.entry-points.pytest11]),
so tests use them without importing anything. Each builds on the one before:

    api (anonymous) -> user (registered) -> auth_api (logged in as user)

plus api_factory / other_api for tests with more than one user.
"""
from collections.abc import Callable, Iterator

import pytest

from qa.api import ConduitApi
from qa.assertions import expect_ok
from qa.builders.conduit import UserAccount, new_user
from qa.models.conduit import UserInResponse
from qa.utils.config import Settings, get_settings


def register_user(api: ConduitApi) -> UserAccount:
    """Registers a new unique account and returns it with its token."""
    account = new_user()
    account.token = expect_ok(api.register(account), UserInResponse, status=201).user.token
    return account


@pytest.fixture(scope="session")
def settings() -> Settings:
    return get_settings()


@pytest.fixture
def api(settings: Settings) -> Iterator[ConduitApi]:
    """An anonymous client. Code after `yield` is teardown, like `await use(x)` in Playwright fixtures."""
    with ConduitApi(settings.conduit_url, timeout=settings.http_timeout) as client:
        yield client


@pytest.fixture
def user(api: ConduitApi) -> UserAccount:
    """A new registered account for each test, so tests stay independent and can run in parallel."""
    return register_user(api)


@pytest.fixture
def auth_api(settings: Settings, user: UserAccount) -> Iterator[ConduitApi]:
    """A client logged in as `user`."""
    with ConduitApi(settings.conduit_url, user=user, timeout=settings.http_timeout) as client:
        yield client


@pytest.fixture
def api_factory(settings: Settings, api: ConduitApi) -> Iterator[Callable[[], ConduitApi]]:
    """For tests with several users (an author and a reader, a follower and the followed).
    Each call registers a new account and returns a client logged in as it; `client.user` holds
    the account. Like browser.newContext() in Playwright. Every client is closed after the test."""
    clients: list[ConduitApi] = []

    def make() -> ConduitApi:
        clients.append(ConduitApi(settings.conduit_url, user=register_user(api), timeout=settings.http_timeout))
        return clients[-1]

    yield make
    for client in clients:
        client.close()


@pytest.fixture
def other_api(api_factory: Callable[[], ConduitApi]) -> ConduitApi:
    """A second logged-in user, for "someone else can't do this" tests."""
    return api_factory()
