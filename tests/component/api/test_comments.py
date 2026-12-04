"""Comments on an article. The `comment` fixture is a comment by `other_api`'s user on `article`.

TODO:
  - the author of a comment can delete it (204), and it's gone from the list
  - commenting on an article that doesn't exist gives 404
  - an anonymous user can read comments but can't add one (403)
"""
import pytest

from qa.api import ConduitApi
from qa.assertions import expect_error, expect_ok
from qa.models.conduit import ArticleForResponse, Comment, CommentInResponse, ListOfCommentsInResponse


@pytest.mark.jira("RW-301")
def test_add_and_list_comments(auth_api: ConduitApi, article: ArticleForResponse) -> None:
    expect_ok(auth_api.add_comment(article.slug, "First!"), CommentInResponse, status=201)

    comments = expect_ok(auth_api.list_comments(article.slug), ListOfCommentsInResponse).comments

    assert [c.body for c in comments] == ["First!"]


@pytest.mark.jira("RW-302")
def test_cannot_delete_someone_elses_comment(auth_api: ConduitApi, article: ArticleForResponse, comment: Comment) -> None:
    # Even the article's author can't delete a reader's comment.
    expect_error(auth_api.delete_comment(article.slug, comment.id), 403)

    comments = expect_ok(auth_api.list_comments(article.slug), ListOfCommentsInResponse).comments
    assert [c.id for c in comments] == [comment.id]
