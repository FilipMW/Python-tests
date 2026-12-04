import pytest
from playwright.sync_api import Page, expect

from tests.realworld.support.factories import UserData
from tests.realworld.ui.pages.login_page import LoginPage


@pytest.mark.smoke
def test_user_can_log_in(page: Page, user: UserData) -> None:
    login = LoginPage(page).open()

    login.login(user.email, user.password)

    # expect() auto-waits and retries, exactly like in TS.
    expect(login.nav_link(user.username)).to_be_visible()
    expect(page).to_have_url("/")

