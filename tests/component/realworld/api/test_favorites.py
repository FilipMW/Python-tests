"""Favourites.

TODO(you):
  - favouriting the same article twice gives 400, and favoritesCount stays 1
  - ?favorited=<username> lists the articles that user favourited
  - an anonymous user can't favourite (403)
"""
from qa.api import ConduitApi


def test_favorite_article(other_api: ConduitApi, article: dict) -> None:
    response = other_api.favorite(article["slug"])

    assert response.status_code == 200
    assert response.json()["article"]["favorited"] is True
    assert response.json()["article"]["favoritesCount"] == 1


def test_unfavorite_restores_count(other_api: ConduitApi, api: ConduitApi, article: dict) -> None:
    other_api.favorite(article["slug"]).raise_for_status()

    response = other_api.unfavorite(article["slug"])

    assert response.status_code == 200
    assert response.json()["article"]["favorited"] is False
    assert api.get_article(article["slug"]).json()["article"]["favoritesCount"] == 0
