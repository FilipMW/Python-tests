"""One function per step of the shop journey (your k6 functions/ folder).

Each function sends one request, checks it, and RETURNS what the next step needs, so a journey
reads as a chain: token -> products -> basket -> order -> payment.
If a step fails, it marks the request as failed and returns None, and the journey stops there,
like an early `return` in a k6 iteration.

Requests are named (`name=`) so stats group per operation, not per URL with IDs in it.
Plain dicts instead of the qa models on purpose: in a load test the generator's CPU is the limit.
"""
import uuid

from locust.clients import ResponseContextManager
from locust.contrib.fasthttp import FastHttpSession

from perf import config


def _url(path: str) -> str:
    return f"{config.STORE_PATH}{path}"


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _expect(resp: ResponseContextManager, status: int) -> dict | None:
    if resp.status_code != status:
        resp.failure(f"expected {status}, got {resp.status_code}: {resp.text[:200]}")
        return None
    return resp.json()


def register_customer(client: FastHttpSession) -> dict | None:
    """Returns the credentials of a new customer: {"email", "password"}."""
    email = f"load_{uuid.uuid4().hex[:12]}@example.com"
    body = {"email": email, "password": "Passw0rd!", "name": "Load Tester"}
    with client.post(_url("/customers"), json=body, name="customers:register", catch_response=True) as resp:
        return {"email": email, "password": body["password"]} if _expect(resp, 201) else None


def create_session(client: FastHttpSession, credentials: dict | None) -> str | None:
    """Guest session without credentials, customer session with them. Returns the token."""
    with client.post(_url("/sessions"), json=credentials or {}, name="sessions:create", catch_response=True) as resp:
        data = _expect(resp, 201)
        return data["token"] if data else None


def browse_catalogue(client: FastHttpSession, pages: int) -> list[dict]:
    """Views `pages` pages of in-stock products and returns everything seen."""
    seen: list[dict] = []
    for page in range(pages):
        params = f"?available=true&limit={config.PAGE_SIZE}&offset={page * config.PAGE_SIZE}"
        with client.get(_url(f"/products{params}"), name="catalogue:list", catch_response=True) as resp:
            data = _expect(resp, 200)
            if data is None:
                break
            seen.extend(data["items"])
    return seen


def create_basket(client: FastHttpSession, token: str) -> int | None:
    with client.post(_url("/baskets"), headers=_auth(token), name="basket:create", catch_response=True) as resp:
        data = _expect(resp, 201)
        return data["id"] if data else None


def add_to_basket(client: FastHttpSession, token: str, basket_id: int, product_id: int, quantity: int) -> bool:
    """True if added. Running out of stock between browsing and adding is normal shop behaviour,
    so a 409 counts as a successful request; the journey just skips the item."""
    body = {"product_id": product_id, "quantity": quantity}
    with client.post(_url(f"/baskets/{basket_id}/items"), json=body, headers=_auth(token), name="basket:add_item", catch_response=True) as resp:
        if resp.status_code == 409:
            resp.success()
            return False
        return _expect(resp, 200) is not None


def checkout(client: FastHttpSession, token: str, basket_id: int, email: str | None) -> int | None:
    """Returns the order id. Guests pass an email; customers don't need to."""
    body = {
        "shipping_address": {"name": "Load Tester", "street": "Main 1", "city": "Krakow", "postcode": "30-001", "country": "PL"},
        "email": email,
    }
    with client.post(_url(f"/baskets/{basket_id}/checkout"), json=body, headers=_auth(token), name="checkout:place_order", catch_response=True) as resp:
        if resp.status_code == 409:  # stock ran out after it was added: a business outcome, not an error
            resp.success()
            return None
        data = _expect(resp, 201)
        return data["id"] if data else None


def pay(client: FastHttpSession, token: str, order_id: int, *, declined: bool) -> str | None:
    """Returns "approved" or "declined"."""
    body = {"method": "card", "card_number": "4000000000000002" if declined else "4242424242424242"}
    with client.post(_url(f"/orders/{order_id}/payment"), json=body, headers=_auth(token), name="payment:pay", catch_response=True) as resp:
        data = _expect(resp, 200)
        return data["status"] if data else None
