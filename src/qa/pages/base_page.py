from playwright.sync_api import Locator, Page


class BasePage:
    """Shared bits of every page. Python Playwright is the same API as TypeScript, in snake_case and without `await`."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.nav = page.locator("nav")

    def nav_link(self, name: str) -> Locator:
        # Not exact: the profile link also holds an avatar <img>, whose alt text joins the accessible name.
        return self.nav.get_by_role("link", name=name)
