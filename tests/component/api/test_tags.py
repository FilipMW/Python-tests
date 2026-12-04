"""Tags.

TODO: a tag whose only article was deleted: is it still listed? Check what the spec says, then test it.
"""
import pytest
from faker import Faker

from qa.api import ConduitApi
from qa.assertions import expect_ok
from qa.builders.conduit import new_article
from qa.models.conduit import ArticleInResponse, TagsInList

fake = Faker()


@pytest.mark.jira("RW-701")
def test_tags_include_a_new_articles_tags(auth_api: ConduitApi, api: ConduitApi) -> None:
    tag = f"tag{fake.unique.random_int(1, 10**9)}"  # unique, so the check can't pass by accident
    expect_ok(auth_api.create_article(new_article(tags=[tag])), ArticleInResponse, status=201)

    tags = expect_ok(api.tags(), TagsInList).tags

    assert tag in tags
