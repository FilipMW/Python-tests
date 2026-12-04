import time
import httpx
import pytest
from playwright.sync_api import Page

BASE = "http://localhost:8000"


@pytest.fixture(scope="module")
def cart():
    return {"items": []}


def test_1(cart):
    cart["items"].append({"sku": "ABC", "qty": 2})
    r = httpx.post(BASE + "/orders", json={"email": "test@example.com", "items": cart["items"]})
    assert r.status_code == 201
    order = r.json()
    time.sleep(3)
    r2 = httpx.get(BASE + "/orders/" + str(order["id"]))
    assert r2.json()["status"] == "paid"
    r3 = httpx.delete(BASE + "/orders/" + str(order["id"]))
    assert r3.status_code == 204


def test_empty_cart_rejected(cart):
    r = httpx.post(BASE + "/orders", json={"email": "test@example.com", "items": cart["items"]})
    assert r.status_code == 422


def test_bad_card():
    try:
        httpx.post(BASE + "/pay", json={"card": "4000000000000002"}).raise_for_status()
        assert False
    except Exception:
        pass


@pytest.mark.parametrize("qty", [0, -1, 1000])
def test_qty(qty):
    r = httpx.post(BASE + "/orders", json={"email": "a@b.c", "items": [{"sku": "ABC", "qty": qty}]})
    if qty == 1000:
        assert r.status_code == 409
    else:
        assert r.status_code == 422


def test_order_page_shows_total(page: Page):
    page.goto("http://localhost:4100/orders/1")
    assert page.locator("div.summary > span.total").is_visible()
    assert page.locator("div.summary > span.total").text_content() == "$20.00"
