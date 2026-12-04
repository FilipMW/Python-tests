"""The external (customer-facing) API: one method per endpoint.

Methods take generated request models and return the raw httpx.Response. Tests decide what to
expect, with qa.assertions: `expect_ok(api.get_product(1), Product)` or `expect_error(resp, 404)`.
"""
import httpx

from qa.api.base import BaseApi, SessionAuth
from qa.models.external import BasketItemAdd, CheckoutRequest, CustomerCreate, PaymentRequest, Session, SessionCreate


class ExternalApi(BaseApi):
    def __init__(self, base_url: str, *, timeout: float = 10.0) -> None:
        super().__init__(base_url, timeout=timeout)
        self.session: Session | None = None
        self._credentials: SessionCreate | None = None
        # Authenticated calls get a guest session automatically; call log_in() for a customer one.
        self.auth = SessionAuth(self._new_token)

    # --- session handling -------------------------------------------------------
    def _new_token(self) -> str:
        response = self.create_session(self._credentials).raise_for_status()
        self.session = Session.model_validate(response.json())
        return self.session.token

    def log_in(self, email: str, password: str) -> Session:
        """Switches this client to a customer session. Later token refreshes log in again."""
        self._credentials = SessionCreate(email=email, password=password)
        self.auth.token = self._new_token()
        return self.session

    # --- endpoints --------------------------------------------------------------
    def create_session(self, body: SessionCreate | None = None) -> httpx.Response:
        return self.request("POST", "/sessions", json=body, authenticated=False)

    def register_customer(self, body: CustomerCreate) -> httpx.Response:
        return self.request("POST", "/customers", json=body, authenticated=False)

    def list_products(
        self, *, search: str | None = None, available: bool | None = None, limit: int | None = None, offset: int | None = None
    ) -> httpx.Response:
        params = {"search": search, "available": available, "limit": limit, "offset": offset}
        return self.request("GET", "/products", params=params, authenticated=False)

    def get_product(self, product_id: int) -> httpx.Response:
        return self.request("GET", f"/products/{product_id}", authenticated=False)

    def create_basket(self) -> httpx.Response:
        return self.request("POST", "/baskets")

    def add_item(self, basket_id: int, body: BasketItemAdd) -> httpx.Response:
        return self.request("POST", f"/baskets/{basket_id}/items", json=body)

    def checkout(self, basket_id: int, body: CheckoutRequest) -> httpx.Response:
        return self.request("POST", f"/baskets/{basket_id}/checkout", json=body)

    def pay(self, order_id: int, body: PaymentRequest) -> httpx.Response:
        return self.request("POST", f"/orders/{order_id}/payment", json=body)

    # TODO(you): the remaining endpoints, following the same pattern. See /store/docs.
    #   GET    /baskets/{basket_id}                    get_basket(basket_id)
    #   DELETE /baskets/{basket_id}/items/{product_id} remove_item(basket_id, product_id)
    #   GET    /orders/{order_id}                      get_order(order_id)
