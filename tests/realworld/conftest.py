"""Fixtures for the RealWorld examples (API and UI tests), from the first version of this project.

pytest finds fixtures in conftest.py by itself, so you don't import them.
A test asks for a fixture by naming it as an argument.
In Playwright Test terms, this file is like a `test.extend({...})` that every spec in this folder gets.
The --api-url option is registered in tests/conftest.py.
"""
from collections.abc import Iterator

import pytest

from tests.realworld.support.conduit_client import ConduitClient
from tests.realworld.support.factories import UserData, new_user


@pytest.fixture(scope="session")
def api_url(request: pytest.FixtureRequest) -> str:
    return request.config.getoption("--api-url")


@pytest.fixture
def api(api_url: str) -> Iterator[ConduitClient]:
    """An anonymous API client. Code after `yield` is teardown, like `await use(x)` in TS fixtures."""
    with ConduitClient(api_url) as client:
        yield client


@pytest.fixture
def user(api: ConduitClient) -> UserData:
    """A new registered user for each test, so tests stay independent and can run in parallel."""
    data = new_user()
    body = api.register(data).raise_for_status().json()
    data.token = body["user"]["token"]
    return data


@pytest.fixture
def auth_api(api_url: str, user: UserData) -> Iterator[ConduitClient]:
    """An API client logged in as `user`."""
    with ConduitClient(api_url, token=user.token) as client:
        yield client
