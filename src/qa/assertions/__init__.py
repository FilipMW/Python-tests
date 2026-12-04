"""Response checks: your custom `expect` matchers, written as functions.

    product = expect_ok(api.get_product(1), Product)              # status + schema -> typed object
    order   = expect_ok(api.checkout(...), Order, status=201)
    error   = expect_error(api.add_item(...), 409, "insufficient_stock")

Validating against the generated model checks the whole body against the spec.
Unknown fields fail too (the models use extra="forbid"), so API drift is caught everywhere.
"""
from typing import Any

import httpx
from pydantic import TypeAdapter, ValidationError

from qa.models.external import ErrorDetail, ErrorResponse

__all__ = ["expect_error", "expect_ok"]


def _describe(response: httpx.Response) -> str:
    return f"{response.request.method} {response.request.url.path} -> {response.status_code}\n{response.text[:1000]}"


def expect_ok[T](response: httpx.Response, model: type[T] | Any, *, status: int = 200) -> T:
    """Checks the status code, validates the body against `model` and returns the parsed object.

    `model` can be a model class or a type like list[Order].
    """
    __tracebackhide__ = True  # pytest: point the failure at the test, not at this helper
    if response.status_code != status:
        raise AssertionError(f"expected HTTP {status}, got:\n{_describe(response)}")
    try:
        return TypeAdapter(model).validate_python(response.json())
    except ValidationError as exc:
        name = getattr(model, "__name__", str(model))
        raise AssertionError(f"response does not match {name}:\n{exc}\n\n{_describe(response)}") from None


def expect_error(response: httpx.Response, status: int, code: str | None = None) -> ErrorDetail:
    """Checks an error response: status code, standard error body, and optionally the error code."""
    __tracebackhide__ = True
    error = expect_ok(response, ErrorResponse, status=status).error
    if code is not None and error.code != code:
        raise AssertionError(f"expected error code {code!r}, got {error.code!r}: {error.message}")
    return error
