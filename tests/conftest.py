"""Root conftest: options and fixtures shared by API and UI tests.

pytest finds fixtures in conftest.py by itself, so you don't import them.
A test asks for a fixture by naming it as an argument.
In Playwright Test terms, this file is like a `test.extend({...})` that every spec gets.
"""
import os
from collections.abc import Iterator

import pytest

from tests.support.conduit_client import ConduitClient
from tests.support.factories import UserData, new_user


def pytest_addoption(parser: pytest.Parser) -> None:
    # Like a value in playwright.config.ts, settable per run: pytest --api-url=http://...
    parser.addoption(
        "--api-url",
        default=os.getenv("API_URL", "http://localhost:8000/api"),
        help="RealWorld API root (env: API_URL)",
    )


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
