"""Worked example of e2e tests: a guest buys a product, verified through both APIs.

TODO(you): a logged-in customer journey, once you've written CustomerBuilder
(src/qa/builders/customer.py): register -> log_in -> basket -> checkout without email -> pay.
"""
import pytest

from qa.api import ExternalApi, InternalApi
from qa.assertions import expect_error, expect_ok
from qa.builders.customer import address
from qa.builders.payment import card
from qa.models import external, internal


@pytest.mark.jira("SHOP-201")
def test_guest_pays_for_order(
    external_api: ExternalApi, internal_api: InternalApi, product: internal.Product, placed_order: external.Order
) -> None:
    payment = expect_ok(external_api.pay(placed_order.id, card()), external.Payment)

    assert payment.status == "approved"
    # Check the result where the business sees it: the back office.
    order = expect_ok(internal_api.get_order(placed_order.id), internal.Order)
    assert order.status == "paid"
    assert order.total_cents == 2 * product.price_cents
    # Stock is taken at checkout: the product had 5, the basket fixture added 2.
    stock_left = expect_ok(external_api.get_product(product.id), external.Product).stock
    assert stock_left == product.stock - 2


@pytest.mark.jira("SHOP-202")
def test_declined_payment_can_be_retried(external_api: ExternalApi, placed_order: external.Order) -> None:
    declined = expect_ok(external_api.pay(placed_order.id, card(declined=True)), external.Payment)
    assert (declined.status, declined.reason) == ("declined", "card_declined")

    approved = expect_ok(external_api.pay(placed_order.id, card()), external.Payment)
    assert approved.status == "approved"

    expect_error(external_api.pay(placed_order.id, card()), 409, "already_paid")


@pytest.mark.jira("SHOP-203")
def test_guest_checkout_requires_email(external_api: ExternalApi, basket_with_items: external.Basket) -> None:
    body = external.CheckoutRequest(shipping_address=address())  # no email

    expect_error(external_api.checkout(basket_with_items.id, body), 422, "email_required")
