from playwright.sync_api import Page, expect

from tests.realworld.support.factories import new_article
from tests.realworld.ui.pages.editor_page import EditorPage


def test_published_article_page_shows_content(logged_in_page: Page) -> None:
    """Publishing through the editor, then opening the article page.

    The page is opened by the slug from the API response, not found through the global feed:
    the feed is sorted oldest-first (a known bug, see test_global_feed_is_newest_first), so a
    new article lands on page 1 only while the database is nearly empty. A test that depends on
    how much data happens to exist passes on a fresh database and fails on a used one.
    """
    page = logged_in_page
    article = new_article(tags=["playwright"])

    created = EditorPage(page).open().publish_article(article)
    page.goto(f"/article/{created['slug']}")

    expect(page.get_by_role("heading", level=1)).to_have_text(article.title)
    expect(page.get_by_text(article.body)).to_be_visible()
    expect(page.get_by_text("playwright", exact=True)).to_be_visible()
