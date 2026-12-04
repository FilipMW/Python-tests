"""Comments on an article.

TODO(you):
  - the author of a comment can delete it (204), and it's gone from the list
  - commenting on an article that doesn't exist gives 404
  - an anonymous user can read comments but can't add one (403)
"""
from qa.api import ConduitApi


def test_add_and_list_comments(auth_api: ConduitApi, article: dict) -> None:
    auth_api.add_comment(article["slug"], "First!").raise_for_status()

    comments = auth_api.list_comments(article["slug"]).json()["comments"]

    assert [c["body"] for c in comments] == ["First!"]


def test_cannot_delete_someone_elses_comment(auth_api: ConduitApi, other_api: ConduitApi, article: dict) -> None:
    comment = other_api.add_comment(article["slug"], "Nice post").raise_for_status().json()["comment"]

    # Even the article's author can't delete a reader's comment.
    response = auth_api.delete_comment(article["slug"], comment["id"])

    assert response.status_code == 403
    assert [c["id"] for c in auth_api.list_comments(article["slug"]).json()["comments"]] == [comment["id"]]
