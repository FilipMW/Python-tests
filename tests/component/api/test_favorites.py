"""Favourites.

TODO:
  - favouriting the same article twice gives 400, and favoritesCount stays 1
  - ?favorited=<username> lists the articles that user favourited
  - an anonymous user can't favourite (403)
"""
import pytest

from qa.api import ConduitApi
from qa.assertions import expect_ok
from qa.models.conduit import ArticleForResponse, ArticleInResponse


@pytest.mark.jira("RW-401")
def test_favorite_article(other_api: ConduitApi, article: ArticleForResponse) -> None:
    favorited = expect_ok(other_api.favorite(article.slug), ArticleInResponse).article

    assert favorited.favorited is True
    assert favorited.favorites_count == 1


@pytest.mark.jira("RW-401")
def test_unfavorite_restores_count(other_api: ConduitApi, api: ConduitApi, article: ArticleForResponse) -> None:
    expect_ok(other_api.favorite(article.slug), ArticleInResponse)

    unfavorited = expect_ok(other_api.unfavorite(article.slug), ArticleInResponse).article

    assert unfavorited.favorited is False
    assert expect_ok(api.get_article(article.slug), ArticleInResponse).article.favorites_count == 0
