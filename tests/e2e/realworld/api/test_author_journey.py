"""E2E worked example: an author's whole path, from sign-up to deleting the article.

A component test checks one endpoint. Here every step uses what the step before returned
(token -> slug -> comment), and each check is about the state the earlier steps built up, as
seen by a *different* user where that matters. That's the same "pushing forward" as the
chained load-test journeys in perf/journeys/.
"""
from collections.abc import Callable

from qa.api import ConduitApi
from qa.builders.conduit import new_article, new_user
from qa.utils.config import Settings


def test_author_publishes_edits_gets_feedback_and_deletes(
    api: ConduitApi, settings: Settings, conduit_api_factory: Callable[[], ConduitApi]
) -> None:
    # 1. Sign up and log in with the new account (the login token is the one the client uses).
    account = new_user()
    assert api.register(account).status_code == 201
    login = api.login(account.email, account.password)
    assert login.status_code == 200
    author = ConduitApi(settings.conduit_url, token=login.json()["user"]["token"])

    with author:
        # 2. Publish.
        draft = new_article(tags=["e2e"])
        created = author.create_article(draft)
        assert created.status_code == 201
        slug = created.json()["article"]["slug"]

        # 3. Edit the title: the slug follows the title, so the old one stops working.
        new_title = f"{draft.title} (updated)"
        edited = author.update_article(slug, title=new_title)
        assert edited.status_code == 200
        old_slug, slug = slug, edited.json()["article"]["slug"]
        assert slug != old_slug
        assert api.get_article(old_slug).status_code == 404

        # 4. A reader finds it by the author's name, favourites it and comments.
        reader = conduit_api_factory()
        listed = reader.list_articles(author=account.username).json()["articles"]
        assert [a["title"] for a in listed] == [new_title]
        assert reader.favorite(slug).status_code == 200
        comment = reader.add_comment(slug, "Thanks, this helped!")
        assert comment.status_code == 201

        # 5. The author sees the feedback.
        article = author.get_article(slug).json()["article"]
        assert (article["favoritesCount"], article["favorited"]) == (1, False)  # favorited is per viewer
        comments = author.list_comments(slug).json()["comments"]
        assert [(c["body"], c["author"]["username"]) for c in comments] == [("Thanks, this helped!", reader.user.username)]

        # 6. Delete: the article and its comments are gone for everyone.
        assert author.delete_article(slug).status_code == 204
        assert reader.get_article(slug).status_code == 404
        assert reader.list_comments(slug).status_code == 404
        assert reader.list_articles(author=account.username).json()["articles"] == []
