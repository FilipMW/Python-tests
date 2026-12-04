"""Test data for the RealWorld (Conduit) API. Every call returns unique data, so tests never
collide, even when they run in parallel against the same database.

    account = new_user()                 # register it with ConduitApi.register(account)
    article = new_article(tags=["qa"])   # publish it with ConduitApi.create_article(article)
"""
from dataclasses import dataclass

from faker import Faker

from qa.models.conduit import ArticleInCreate

fake = Faker()
PASSWORD = "Passw0rd!"


@dataclass
class UserAccount:
    """A test account as the test knows it: the password stays, and the token arrives on sign-up."""

    username: str
    email: str
    password: str = PASSWORD
    token: str | None = None


def new_user() -> UserAccount:
    suffix = fake.unique.bothify("??##??##").lower()
    return UserAccount(username=f"qa_{suffix}", email=f"qa_{suffix}@example.com")


def new_article(tags: list[str] | None = None) -> ArticleInCreate:
    return ArticleInCreate(
        title=f"{fake.sentence(nb_words=4).rstrip('.')} {fake.unique.random_int(1, 10**9)}",
        description=fake.sentence(),
        body=fake.paragraph(nb_sentences=5),
        tag_list=tags if tags is not None else [fake.word(), fake.word()],
    )
