"""Browser fixtures, on top of the base ones. Imported by the conftest.py of the UI folders only,
so API-only folders don't load anything browser-related.
"""
import pytest
from playwright.sync_api import Page

from qa.builders.conduit import UserAccount


@pytest.fixture
def logged_in_page(page: Page, user: UserAccount) -> Page:
    """Logs in without the UI: the account is created through the API (the `user` fixture),
    and its token is put where the app keeps it before any page script runs.

    The Python version of Playwright's "authenticate once, reuse storageState" pattern, and much
    faster than typing into the login form in every test.
    """
    page.add_init_script(f"window.localStorage.setItem('jwt', {user.token!r});")
    return page
