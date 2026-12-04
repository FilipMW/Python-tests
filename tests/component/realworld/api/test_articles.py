"""Articles: create, read, filter, edit, delete. Comments, favourites and the feed have their own modules.

The `article` fixture (qa/fixtures/conduit.py) publishes one as `user` and deletes it afterwards.

TODO(you):
  - creating an article without a title gives 422; parametrize over title / description / body
  - a slug that doesn't exist gives 404, for GET, PUT and DELETE (parametrize over the method)
  - someone else can't delete the article either (403), like the edit test below
  - filter by tag: ?tag= returns the new article (give it a unique tag, so other tests' data can't interfere)
"""
import pytest

from qa.api import ConduitApi
from qa.builders.conduit import UserData, new_article


@pytest.mark.smoke
def test_create_article(auth_api: ConduitApi, user: UserData) -> None:
    data = new_article(tags=["pytest", "qa"])

    response = auth_api.create_article(data)

    assert response.status_code == 201
    body = response.json()["article"]
    assert body["title"] == data.title
    assert body["author"]["username"] == user.username
    assert sorted(body["tagList"]) == ["pytest", "qa"]
    auth_api.delete_article(body["slug"])


def test_anonymous_user_cannot_create_article(api: ConduitApi) -> None:
    assert api.create_article(new_article()).status_code == 403


def test_get_article_by_slug(api: ConduitApi, article: dict) -> None:
    response = api.get_article(article["slug"])

    assert response.status_code == 200
    assert response.json()["article"]["title"] == article["title"]


def test_filter_articles_by_author(api: ConduitApi, user: UserData, article: dict) -> None:
    response = api.list_articles(author=user.username)

    assert response.status_code == 200
    slugs = [a["slug"] for a in response.json()["articles"]]
    assert slugs == [article["slug"]]


def test_only_the_author_can_edit(other_api: ConduitApi, auth_api: ConduitApi, article: dict) -> None:
    response = other_api.update_article(article["slug"], body="Rewritten by someone else")

    assert response.status_code == 403
    assert auth_api.get_article(article["slug"]).json()["article"]["body"] == article["body"]  # unchanged


def test_deleted_article_is_gone(auth_api: ConduitApi, article: dict) -> None:
    assert auth_api.delete_article(article["slug"]).status_code == 204
    assert auth_api.get_article(article["slug"]).status_code == 404


@pytest.mark.xfail(
    strict=True,
    reason="BUG: articlesCount is the number of articles in the returned page, not the total "
    "the spec requires for pagination (limit=1 gives articlesCount=1). Found by the load test.",
)
def test_articles_count_is_total_not_page_size(auth_api: ConduitApi, user: UserData) -> None:
    for _ in range(2):
        auth_api.create_article(new_article()).raise_for_status()

    body = auth_api.list_articles(author=user.username, limit=1).json()

    assert len(body["articles"]) == 1
    assert body["articlesCount"] == 2
