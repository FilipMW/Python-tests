"""Low-level HTTP: one httpx client per API object, request/response logging and session tokens.

The API objects (external.py, internal.py) build on this and add one method per endpoint.
"""
import logging
import time
from collections.abc import Callable, Generator
from types import TracebackType
from typing import Any, Self

import httpx
from pydantic import BaseModel

log = logging.getLogger("qa.api")
# httpx logs every request at INFO too; ours is more detailed, so keep only httpx warnings.
logging.getLogger("httpx").setLevel(logging.WARNING)

Json = dict[str, Any] | list[Any] | BaseModel | None


class SessionAuth(httpx.Auth):
    """Adds `Authorization: Bearer <token>` and handles the token's lifecycle.

    - No token yet: creates one on the first authenticated request (lazy, like a TS getter).
    - The server says the session expired: creates a new token and retries the request once.

    `create_token` is a callback, so this class doesn't need to know how sessions are made.
    """

    requires_response_body = True  # needed to read the error code from a 401 response

    def __init__(self, create_token: Callable[[], str]) -> None:
        self._create_token = create_token
        self.token: str | None = None

    def auth_flow(self, request: httpx.Request) -> Generator[httpx.Request, httpx.Response, None]:
        if self.token is None:
            self.token = self._create_token()
        request.headers["Authorization"] = f"Bearer {self.token}"
        response = yield request

        if response.status_code == 401 and _error_code(response) == "session_expired":
            log.info("session expired, creating a new one and retrying %s %s", request.method, request.url.path)
            self.token = self._create_token()
            request.headers["Authorization"] = f"Bearer {self.token}"
            yield request


def _error_code(response: httpx.Response) -> str | None:
    try:
        return response.json()["error"]["code"]
    except (ValueError, KeyError, TypeError):
        return None


class BaseApi:
    def __init__(self, base_url: str, *, timeout: float = 10.0, headers: dict[str, str] | None = None) -> None:
        self.auth: httpx.Auth | None = None  # subclasses set this when the API needs a session
        self._http = httpx.Client(
            base_url=base_url,
            timeout=timeout,
            headers=headers,
            event_hooks={"request": [self._log_request], "response": [self._log_response]},
        )

    # `with ExternalApi(...) as api:` closes the connection pool at the end.
    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        json: Json = None,
        params: dict[str, Any] | None = None,
        authenticated: bool = True,
    ) -> httpx.Response:
        """Sends a request and returns the raw response; checking it is the caller's job.

        Pydantic models are serialised for you. `authenticated=False` skips the session token,
        for endpoints that create sessions and for negative tests ("no token -> 401").
        """
        if isinstance(json, BaseModel):
            json = json.model_dump(mode="json", exclude_none=True)
        if params:
            params = {k: v for k, v in params.items() if v is not None}
        auth = self.auth if authenticated and self.auth is not None else None
        return self._http.request(method, path, json=json, params=params, auth=auth or httpx.USE_CLIENT_DEFAULT)

    # Logs go through Python logging. pytest shows them under "Captured log call" when a test fails,
    # and `pytest --log-cli-level=INFO` prints them live.
    @staticmethod
    def _log_request(request: httpx.Request) -> None:
        request.extensions["qa_started"] = time.perf_counter()
        body = request.content.decode(errors="replace")[:500] if request.content else ""
        log.info("-> %s %s %s", request.method, request.url, body)

    @staticmethod
    def _log_response(response: httpx.Response) -> None:
        response.read()
        elapsed_ms = (time.perf_counter() - response.request.extensions.get("qa_started", time.perf_counter())) * 1000
        log.info(
            "<- %s %s %s (%.0f ms) %s",
            response.status_code,
            response.request.method,
            response.request.url.path,
            elapsed_ms,
            response.text[:500],
        )
