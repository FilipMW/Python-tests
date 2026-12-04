"""Profile pages. All blocked by one routing bug, recorded as a strict xfail
(see test_login.py for what strict means).
"""
import pytest
from playwright.sync_api import Page, expect

from qa.builders.conduit import UserAccount


@pytest.mark.xfail(
    strict=True,
    reason="BUG: route '/@:username' uses a partial dynamic segment, which React Router v6 "
    "does not match, so every profile page renders empty.",
)
def test_profile_page_shows_username(logged_in_page: Page, user: UserAccount) -> None:
    logged_in_page.goto(f"/@{user.username}")

    expect(logged_in_page.get_by_role("heading", name=user.username)).to_be_visible(timeout=3000)
