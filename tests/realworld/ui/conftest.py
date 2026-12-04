import pytest
from playwright.sync_api import Page

from tests.realworld.support.factories import UserData


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Adds the `ui` marker to every test in this folder, so `pytest -m "not ui"` skips them."""
    for item in items:
        if "tests/realworld/ui/" in item.nodeid.replace("\\", "/"):
            item.add_marker(pytest.mark.ui)


@pytest.fixture
def logged_in_page(page: Page, user: UserData) -> Page:
    """Logs in without the UI: the user is created through the API (the `user` fixture),
    and the token is put where the app keeps it before any page script runs.

    This is the Python version of Playwright's "authenticate once, reuse storageState"
    pattern. It is much faster than typing into the login form in every test.
    """
    page.add_init_script(f"window.localStorage.setItem('jwt', {user.token!r});")
    return page
