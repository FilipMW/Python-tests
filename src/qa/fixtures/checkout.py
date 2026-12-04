"""Checkout fixtures for the external API. Each builds on the one before, so a test asks for
the state it needs and gets everything leading up to it:

    product -> basket_with_items -> placed_order

Not a global plugin: a test stage opts in by importing these in its conftest.py
(see tests/e2e/conftest.py). That keeps feature fixtures out of stages that don't use them.
"""
import pytest

from qa.api import ExternalApi, InternalApi
from qa.assertions import expect_ok
from qa.builders.catalogue import ProductBuilder
from qa.builders.customer import address
from qa.models import external, internal


@pytest.fixture
def product(internal_api: InternalApi) -> internal.Product:
    """A product created for this test only, so other tests can't change its stock."""
    return ProductBuilder().with_stock(5).create(internal_api)


@pytest.fixture
def basket_with_items(external_api: ExternalApi, product: internal.Product) -> external.Basket:
    basket = expect_ok(external_api.create_basket(), external.Basket, status=201)
    item = external.BasketItemAdd(product_id=product.id, quantity=2)
    return expect_ok(external_api.add_item(basket.id, item), external.Basket)


@pytest.fixture
def placed_order(external_api: ExternalApi, basket_with_items: external.Basket) -> external.Order:
    """A guest order awaiting payment."""
    body = external.CheckoutRequest(shipping_address=address(), email="guest@example.com")
    return expect_ok(external_api.checkout(basket_with_items.id, body), external.Order, status=201)
