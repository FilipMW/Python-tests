"""The RealWorld ("Conduit") API: one method per endpoint, returning the raw httpx.Response.

Same pattern as the shop's API objects, so requests and responses are logged by BaseApi.
Conduit sends its JWT as `Authorization: Token <jwt>`, not `Bearer`, and has no session refresh:
a client is either anonymous or logged in as one user.

    api = ConduitApi(url)                      # anonymous
    api = ConduitApi(url, token=user.token)    # logged in as `user`
"""
from collections.abc import Generator
from typing import Any

import httpx

from qa.api.base import BaseApi
from qa.builders.conduit import ArticleData, UserData


class TokenAuth(httpx.Auth):
    def __init__(self, token: str) -> None:
        self.token = token

    def auth_flow(self, request: httpx.Request) -> Generator[httpx.Request, httpx.Response, None]:
        request.headers["Authorization"] = f"Token {self.token}"
        yield request


class ConduitApi(BaseApi):
    def __init__(self, base_url: str, *, token: str | None = None, user: UserData | None = None, timeout: float = 10.0) -> None:
        super().__init__(base_url, timeout=timeout)
        self.user = user  # who this client is logged in as, if a fixture made it for a user
        token = token or (user.token if user else None)
        self.auth = TokenAuth(token) if token else None

    # --- users and profiles -----------------------------------------------------
    def register(self, user: UserData) -> httpx.Response:
        body = {"user": {"username": user.username, "email": user.email, "password": user.password}}
        return self.request("POST", "/users", json=body, authenticated=False)

    def login(self, email: str, password: str) -> httpx.Response:
        return self.request("POST", "/users/login", json={"user": {"email": email, "password": password}}, authenticated=False)

    def current_user(self) -> httpx.Response:
        return self.request("GET", "/user")

    def update_user(self, **fields: str) -> httpx.Response:
        """update_user(bio="...", image="...") changes only the fields given."""
        return self.request("PUT", "/user", json={"user": fields})

    def get_profile(self, username: str) -> httpx.Response:
        return self.request("GET", f"/profiles/{username}")

    def follow(self, username: str) -> httpx.Response:
        return self.request("POST", f"/profiles/{username}/follow")

    def unfollow(self, username: str) -> httpx.Response:
        return self.request("DELETE", f"/profiles/{username}/follow")

    # --- articles -----------------------------------------------------------------
    def list_articles(
        self,
        *,
        author: str | None = None,
        tag: str | None = None,
        favorited: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> httpx.Response:
        params: dict[str, Any] = {"author": author, "tag": tag, "favorited": favorited, "limit": limit, "offset": offset}
        return self.request("GET", "/articles", params=params)

    def feed(self, *, limit: int | None = None, offset: int | None = None) -> httpx.Response:
        """Articles by the authors this user follows."""
        return self.request("GET", "/articles/feed", params={"limit": limit, "offset": offset})

    def get_article(self, slug: str) -> httpx.Response:
        return self.request("GET", f"/articles/{slug}")

    def create_article(self, article: ArticleData) -> httpx.Response:
        return self.request("POST", "/articles", json={"article": article.to_api()})

    def update_article(self, slug: str, **fields: str) -> httpx.Response:
        """update_article(slug, body="...") changes only the fields given. A new title changes the slug."""
        return self.request("PUT", f"/articles/{slug}", json={"article": fields})

    def delete_article(self, slug: str) -> httpx.Response:
        return self.request("DELETE", f"/articles/{slug}")

    def favorite(self, slug: str) -> httpx.Response:
        return self.request("POST", f"/articles/{slug}/favorite")

    def unfavorite(self, slug: str) -> httpx.Response:
        return self.request("DELETE", f"/articles/{slug}/favorite")

    # --- comments and tags ----------------------------------------------------------
    def add_comment(self, slug: str, body: str) -> httpx.Response:
        return self.request("POST", f"/articles/{slug}/comments", json={"comment": {"body": body}})

    def list_comments(self, slug: str) -> httpx.Response:
        return self.request("GET", f"/articles/{slug}/comments")

    def delete_comment(self, slug: str, comment_id: int) -> httpx.Response:
        return self.request("DELETE", f"/articles/{slug}/comments/{comment_id}")

    def tags(self) -> httpx.Response:
        return self.request("GET", "/tags", authenticated=False)
