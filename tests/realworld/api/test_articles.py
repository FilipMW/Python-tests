from collections.abc import Iterator

import pytest

from tests.realworld.support.conduit_client import ConduitClient
from tests.realworld.support.factories import UserData, new_article

pytestmark = pytest.mark.api


@pytest.fixture
def article(auth_api: ConduitClient) -> Iterator[dict]:
    """Creates an article for the test and deletes it afterwards, even if the test fails."""
    created = auth_api.create_article(new_article()).raise_for_status().json()["article"]
    yield created
    auth_api.delete_article(created["slug"])  # teardown; ignore the result if the test already deleted it


@pytest.mark.smoke
def test_create_article(auth_api: ConduitClient, user: UserData) -> None:
    data = new_article(tags=["pytest", "qa"])

    response = auth_api.create_article(data)

    assert response.status_code == 201
    body = response.json()["article"]
    assert body["title"] == data.title
    assert body["author"]["username"] == user.username
    assert sorted(body["tagList"]) == ["pytest", "qa"]
    auth_api.delete_article(body["slug"])


def test_anonymous_user_cannot_create_article(api: ConduitClient) -> None:
    assert api.create_article(new_article()).status_code == 403


def test_get_article_by_slug(api: ConduitClient, article: dict) -> None:
    response = api.get_article(article["slug"])

    assert response.status_code == 200
    assert response.json()["article"]["title"] == article["title"]


def test_filter_articles_by_author(api: ConduitClient, user: UserData, article: dict) -> None:
    response = api.list_articles(author=user.username)

    assert response.status_code == 200
    slugs = [a["slug"] for a in response.json()["articles"]]
    assert slugs == [article["slug"]]


def test_favorite_article(auth_api: ConduitClient, article: dict) -> None:
    response = auth_api.favorite(article["slug"])

    assert response.status_code == 200
    assert response.json()["article"]["favorited"] is True
    assert response.json()["article"]["favoritesCount"] == 1


def test_add_and_list_comments(auth_api: ConduitClient, article: dict) -> None:
    auth_api.add_comment(article["slug"], "First!").raise_for_status()

    comments = auth_api.list_comments(article["slug"]).json()["comments"]

    assert [c["body"] for c in comments] == ["First!"]


def test_deleted_article_is_gone(auth_api: ConduitClient, article: dict) -> None:
    assert auth_api.delete_article(article["slug"]).status_code == 204
    assert auth_api.get_article(article["slug"]).status_code == 404


@pytest.mark.xfail(
    strict=True,
    reason="BUG: articlesCount is the number of articles in the returned page, not the total "
    "the spec requires for pagination (limit=1 gives articlesCount=1). Found by the load test.",
)
def test_articles_count_is_total_not_page_size(auth_api: ConduitClient, user: UserData) -> None:
    for _ in range(2):
        auth_api.create_article(new_article()).raise_for_status()

    body = auth_api.list_articles(author=user.username, limit=1).json()

    assert len(body["articles"]) == 1
    assert body["articlesCount"] == 2


@pytest.mark.xfail(
    strict=True,
    reason="BUG: articles are listed oldest-first (ORDER BY created_at without DESC); "
    "the spec says most recent first. New articles end up on the last page of the global feed.",
)
def test_global_feed_is_newest_first(auth_api: ConduitClient, user: UserData) -> None:
    first = auth_api.create_article(new_article()).raise_for_status().json()["article"]["slug"]
    second = auth_api.create_article(new_article()).raise_for_status().json()["article"]["slug"]

    slugs = [a["slug"] for a in auth_api.list_articles(author=user.username).json()["articles"]]

    assert slugs == [second, first]
