"""RealWorld UI fixtures, on top of qa.fixtures.conduit (they need its `user`).

Imported by the conftest.py of the UI folders only, so API-only folders don't load anything
browser-related.
"""
import pytest
from playwright.sync_api import Page

from qa.builders.conduit import UserData


@pytest.fixture
def logged_in_page(page: Page, user: UserData) -> Page:
    """Logs in without the UI: the user is created through the API (the `user` fixture),
    and the token is put where the app keeps it before any page script runs.

    This is the Python version of Playwright's "authenticate once, reuse storageState"
    pattern. It is much faster than typing into the login form in every test.
    """
    page.add_init_script(f"window.localStorage.setItem('jwt', {user.token!r});")
    return page
