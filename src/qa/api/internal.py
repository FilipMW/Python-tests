"""The internal (back-office) API: test setup and verification that customers can't do,
like creating products, changing stock and reading any order."""
import httpx

from qa.api.base import BaseApi
from qa.models.internal import ProductCreate, StockUpdate


class InternalApi(BaseApi):
    def __init__(self, base_url: str, *, api_key: str, timeout: float = 10.0) -> None:
        # A static key, so a fixed header is enough. No session handling needed.
        super().__init__(base_url, timeout=timeout, headers={"X-Admin-Key": api_key})

    def create_product(self, body: ProductCreate) -> httpx.Response:
        return self.request("POST", "/products", json=body)

    def set_stock(self, product_id: int, body: StockUpdate) -> httpx.Response:
        return self.request("PUT", f"/products/{product_id}/stock", json=body)

    def get_order(self, order_id: int) -> httpx.Response:
        return self.request("GET", f"/orders/{order_id}")

    # TODO(you): GET /orders?email=&status=  ->  list_orders(email=None, status=None)
