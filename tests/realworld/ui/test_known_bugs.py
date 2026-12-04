"""Real bugs found in the app under test, recorded as strict xfails.

strict=True means: if a test here starts passing, the run FAILS ("XPASS(strict)").
That tells you the bug was fixed and the marker should be removed. A plain xfail
would quietly pass instead, and nobody would notice.
"""
import pytest
from playwright.sync_api import Page, expect

from tests.realworld.support.factories import UserData
from tests.realworld.ui.pages.login_page import LoginPage


@pytest.mark.xfail(
    strict=True,
    reason="BUG: route '/@:username' uses a partial dynamic segment, which React Router v6 "
    "does not match, so every profile page renders empty.",
)
def test_profile_page_shows_username(logged_in_page: Page, user: UserData) -> None:
    logged_in_page.goto(f"/@{user.username}")

    expect(logged_in_page.get_by_role("heading", name=user.username)).to_be_visible(timeout=3000)


@pytest.mark.xfail(
    strict=True,
    reason="BUG: backend returns errors as a list, not the {field: [messages]} object from the spec. "
    "The frontend's ListErrors crashes on it and the login page goes blank.",
)
def test_wrong_password_shows_error(page: Page, user: UserData) -> None:
    login = LoginPage(page).open()

    login.login(user.email, "not-the-password")

    expect(login.errors).to_be_visible(timeout=3000)
    expect(page).to_have_url("/login")
