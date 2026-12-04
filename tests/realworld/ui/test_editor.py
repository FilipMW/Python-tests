from playwright.sync_api import Page, expect

from tests.realworld.support.factories import new_article
from tests.realworld.ui.pages.editor_page import EditorPage


def test_published_article_appears_in_global_feed(logged_in_page: Page) -> None:
    page = logged_in_page
    article = new_article(tags=["playwright"])

    created = EditorPage(page).open().publish_article(article)

    page.goto("/")
    page.get_by_role("button", name="Global Feed").click()
    page.get_by_role("heading", name=article.title).click()

    expect(page).to_have_url(f"/article/{created['slug']}")
    expect(page.get_by_role("heading", level=1)).to_have_text(article.title)
    expect(page.get_by_text(article.body)).to_be_visible()
