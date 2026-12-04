"""A thin client for the RealWorld API.

Tests call readable methods (`api.create_article(...)`) instead of building URLs and JSON themselves.
Methods return the raw httpx.Response, so tests can still check status codes and error bodies.
"""
from types import TracebackType
from typing import Self

import httpx

from tests.realworld.support.factories import ArticleData, UserData


class ConduitClient:
    def __init__(self, base_url: str, token: str | None = None, timeout: float = 10.0) -> None:
        headers = {"Authorization": f"Token {token}"} if token else {}  # Conduit uses "Token", not "Bearer"
        self._http = httpx.Client(base_url=base_url, headers=headers, timeout=timeout)

    # The context manager closes the connection pool, like `await request.dispose()` in Playwright.
    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None) -> None:
        self._http.close()

    # --- users ---
    def register(self, user: UserData) -> httpx.Response:
        return self._http.post("/users", json={"user": {"username": user.username, "email": user.email, "password": user.password}})

    def login(self, email: str, password: str) -> httpx.Response:
        return self._http.post("/users/login", json={"user": {"email": email, "password": password}})

    def current_user(self) -> httpx.Response:
        return self._http.get("/user")

    # --- articles ---
    def create_article(self, article: ArticleData) -> httpx.Response:
        return self._http.post("/articles", json={"article": article.to_api()})

    def get_article(self, slug: str) -> httpx.Response:
        return self._http.get(f"/articles/{slug}")

    def list_articles(self, **params: str | int) -> httpx.Response:
        return self._http.get("/articles", params=params)

    def delete_article(self, slug: str) -> httpx.Response:
        return self._http.delete(f"/articles/{slug}")

    def favorite(self, slug: str) -> httpx.Response:
        return self._http.post(f"/articles/{slug}/favorite")

    # --- comments ---
    def add_comment(self, slug: str, body: str) -> httpx.Response:
        return self._http.post(f"/articles/{slug}/comments", json={"comment": {"body": body}})

    def list_comments(self, slug: str) -> httpx.Response:
        return self._http.get(f"/articles/{slug}/comments")
