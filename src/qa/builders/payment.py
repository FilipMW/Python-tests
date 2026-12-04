"""Payment data. The shop declines cards ending in 0002, like Stripe's test cards."""
from qa.models.external import PaymentRequest

APPROVED_CARD = "4242424242424242"
DECLINED_CARD = "4000000000000002"


def card(*, declined: bool = False) -> PaymentRequest:
    return PaymentRequest(method="card", card_number=DECLINED_CARD if declined else APPROVED_CARD)
