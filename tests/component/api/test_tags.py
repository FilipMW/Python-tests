"""Tags.

TODO: a tag whose only article was deleted: is it still listed? Check what the spec says, then test it.
"""
import pytest

from qa.api import ConduitApi
from qa.assertions import expect_ok
from qa.builders.conduit import new_article, new_tag
from qa.models.conduit import ArticleInResponse, TagsInList


@pytest.mark.jira("RW-701")
def test_tags_include_a_new_articles_tags(auth_api: ConduitApi, api: ConduitApi) -> None:
    tag = new_tag()
    expect_ok(auth_api.create_article(new_article(tags=[tag])), ArticleInResponse, status=201)

    tags = expect_ok(api.tags(), TagsInList).tags

    assert tag in tags
