"""Worked example of a component test module for the basket endpoints.

TODO(you): more component modules, one per area, e.g. test_catalogue.py (search, paging,
?available=), test_sessions.py (guest vs. customer, bad credentials), test_payment.py.
"""
from collections.abc import Callable

import pytest

from qa.api import ExternalApi, InternalApi
from qa.assertions import expect_error, expect_ok
from qa.builders.catalogue import ProductBuilder
from qa.models.external import Basket, BasketItemAdd


@pytest.mark.jira("SHOP-101")
def test_add_item_updates_totals(external_api: ExternalApi, internal_api: InternalApi) -> None:
    product = ProductBuilder().priced(1250).create(internal_api)
    basket = expect_ok(external_api.create_basket(), Basket, status=201)

    updated = expect_ok(external_api.add_item(basket.id, BasketItemAdd(product_id=product.id, quantity=3)), Basket)

    assert [(i.product_id, i.quantity) for i in updated.items] == [(product.id, 3)]
    assert updated.total_cents == 3 * 1250


@pytest.mark.jira("SHOP-102")
@pytest.mark.parametrize(
    ("stock", "quantity"),
    [
        pytest.param(0, 1, id="out-of-stock"),
        pytest.param(2, 3, id="more-than-stock"),
    ],
)
def test_cannot_add_more_than_stock(external_api: ExternalApi, internal_api: InternalApi, stock: int, quantity: int) -> None:
    product = ProductBuilder().with_stock(stock).create(internal_api)
    basket = expect_ok(external_api.create_basket(), Basket, status=201)

    response = external_api.add_item(basket.id, BasketItemAdd(product_id=product.id, quantity=quantity))

    expect_error(response, 409, "insufficient_stock")


@pytest.mark.jira("SHOP-103")
def test_basket_is_private_to_its_session(external_api_factory: Callable[[], ExternalApi]) -> None:
    owner, stranger = external_api_factory(), external_api_factory()
    basket = expect_ok(owner.create_basket(), Basket, status=201)

    # The stranger gets 404, not 403: the API doesn't reveal that the basket exists.
    expect_error(stranger.add_item(basket.id, BasketItemAdd(product_id=1, quantity=1)), 404, "basket_not_found")


def test_basket_needs_a_session(external_api: ExternalApi) -> None:
    response = external_api.request("POST", "/baskets", authenticated=False)

    expect_error(response, 401, "unauthorized")
