"""Test data for the RealWorld (Conduit) API. Every call returns unique data, so tests never collide,
even when they run in parallel against the same database.

    user = new_user()                    # register it with ConduitApi.register(user)
    article = new_article(tags=["qa"])   # publish it with ConduitApi.create_article(article)
"""
from dataclasses import dataclass, field

from faker import Faker

fake = Faker()


@dataclass
class UserData:
    username: str
    email: str
    password: str
    token: str | None = None


@dataclass
class ArticleData:
    title: str
    description: str
    body: str
    tag_list: list[str] = field(default_factory=list)

    def to_api(self) -> dict:
        return {"title": self.title, "description": self.description, "body": self.body, "tagList": self.tag_list}


def new_user() -> UserData:
    suffix = fake.unique.bothify("??##??##").lower()
    return UserData(username=f"qa_{suffix}", email=f"qa_{suffix}@example.com", password="Passw0rd!")


def new_article(tags: list[str] | None = None) -> ArticleData:
    return ArticleData(
        title=f"{fake.sentence(nb_words=4).rstrip('.')} {fake.unique.random_int(1, 10**9)}",
        description=fake.sentence(),
        body=fake.paragraph(nb_sentences=5),
        tag_list=tags if tags is not None else [fake.word(), fake.word()],
    )
