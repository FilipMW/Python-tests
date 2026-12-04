"""Tags.

TODO(you): a tag whose only article was deleted: is it still listed? Check what the spec says, then test it.
"""
from faker import Faker

from qa.api import ConduitApi
from qa.builders.conduit import new_article

fake = Faker()


def test_tags_include_a_new_articles_tags(auth_api: ConduitApi, api: ConduitApi) -> None:
    tag = f"tag{fake.unique.random_int(1, 10**9)}"  # unique, so the check can't pass by accident
    auth_api.create_article(new_article(tags=[tag])).raise_for_status()

    response = api.tags()

    assert response.status_code == 200
    assert tag in response.json()["tags"]
