"""Article lists: the global list (/articles) and the personal feed (/articles/feed).

TODO(you):
  - the feed requires a token (403 here; see the 401-vs-403 TODO in test_users.py)
  - limit and offset: with 3 articles by one author, limit=2 offset=2 returns 1
  - the feed is empty for a user who follows nobody
"""
from collections.abc import Callable

import pytest

from qa.api import ConduitApi
from qa.builders.conduit import UserData, new_article


def test_feed_shows_only_followed_authors(conduit_api_factory: Callable[[], ConduitApi]) -> None:
    reader, followed, not_followed = conduit_api_factory(), conduit_api_factory(), conduit_api_factory()
    reader.follow(followed.user.username).raise_for_status()
    wanted = followed.create_article(new_article()).raise_for_status().json()["article"]
    not_followed.create_article(new_article()).raise_for_status()

    response = reader.feed()

    assert response.status_code == 200
    assert [a["slug"] for a in response.json()["articles"]] == [wanted["slug"]]


@pytest.mark.xfail(
    strict=True,
    reason="BUG: articles are listed oldest-first (ORDER BY created_at without DESC); "
    "the spec says most recent first. New articles end up on the last page of the global feed.",
)
def test_global_feed_is_newest_first(auth_api: ConduitApi, user: UserData) -> None:
    first = auth_api.create_article(new_article()).raise_for_status().json()["article"]["slug"]
    second = auth_api.create_article(new_article()).raise_for_status().json()["article"]["slug"]

    slugs = [a["slug"] for a in auth_api.list_articles(author=user.username).json()["articles"]]

    assert slugs == [second, first]
