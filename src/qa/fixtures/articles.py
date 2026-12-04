"""Article fixtures, on top of the base ones:

    auth_api -> article (published by `user`) -> comment (on it, by `other_api`)

Not a global plugin: a folder opts in by importing these in its conftest.py
(tests/component/api/conftest.py). That keeps feature fixtures out of folders that don't use them.
"""
from collections.abc import Iterator

import pytest

from qa.api import ConduitApi
from qa.assertions import expect_ok
from qa.builders.conduit import new_article
from qa.models.conduit import ArticleForResponse, ArticleInResponse, Comment, CommentInResponse


@pytest.fixture
def article(auth_api: ConduitApi) -> Iterator[ArticleForResponse]:
    """An article published by `user`, deleted afterwards even if the test fails."""
    created = expect_ok(auth_api.create_article(new_article()), ArticleInResponse, status=201).article
    yield created
    auth_api.delete_article(created.slug)  # ignore the result: the test may have deleted it already


@pytest.fixture
def comment(other_api: ConduitApi, article: ArticleForResponse) -> Comment:
    """A comment by `other_api`'s user on `article`."""
    return expect_ok(other_api.add_comment(article.slug, "Nice post"), CommentInResponse, status=201).comment
