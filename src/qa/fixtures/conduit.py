"""RealWorld (Conduit) API fixtures. Each builds on the one before:

    api (anonymous) -> user (registered) -> auth_api (logged in as user) -> article (published by user)

Not a global plugin, like the checkout fixtures: a stage folder opts in by importing these in its
conftest.py (tests/component/realworld/conftest.py, tests/e2e/realworld/conftest.py).
"""
from collections.abc import Callable, Iterator

import pytest

from qa.api import ConduitApi
from qa.builders.conduit import UserData, new_article, new_user
from qa.utils.config import Settings


def register_user(api: ConduitApi) -> UserData:
    """Registers a new unique user and returns it with its token."""
    data = new_user()
    data.token = api.register(data).raise_for_status().json()["user"]["token"]
    return data


@pytest.fixture
def api(settings: Settings) -> Iterator[ConduitApi]:
    """An anonymous client. Code after `yield` is teardown, like `await use(x)` in TS fixtures."""
    with ConduitApi(settings.conduit_url, timeout=settings.http_timeout) as client:
        yield client


@pytest.fixture
def user(api: ConduitApi) -> UserData:
    """A new registered user for each test, so tests stay independent and can run in parallel."""
    return register_user(api)


@pytest.fixture
def auth_api(settings: Settings, user: UserData) -> Iterator[ConduitApi]:
    """A client logged in as `user`."""
    with ConduitApi(settings.conduit_url, user=user, timeout=settings.http_timeout) as client:
        yield client


@pytest.fixture
def conduit_api_factory(settings: Settings, api: ConduitApi) -> Iterator[Callable[[], ConduitApi]]:
    """For tests with more than one user (an author and a reader, a follower and the followed).
    Each call registers a new user and returns a client logged in as them; `client.user` holds
    their data. Every client it makes is closed after the test."""
    clients: list[ConduitApi] = []

    def make() -> ConduitApi:
        clients.append(ConduitApi(settings.conduit_url, user=register_user(api), timeout=settings.http_timeout))
        return clients[-1]

    yield make
    for client in clients:
        client.close()


@pytest.fixture
def other_api(conduit_api_factory: Callable[[], ConduitApi]) -> ConduitApi:
    """A second logged-in user, for "someone else can't do this" tests."""
    return conduit_api_factory()


@pytest.fixture
def article(auth_api: ConduitApi) -> Iterator[dict]:
    """An article published by `user`, deleted afterwards even if the test fails."""
    created = auth_api.create_article(new_article()).raise_for_status().json()["article"]
    yield created
    auth_api.delete_article(created["slug"])  # ignore the result: the test may have deleted it already
