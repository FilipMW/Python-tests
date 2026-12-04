"""Builders for catalogue data: create products through the internal API, find them through the external one.

Worked example of the builder pattern. Defaults give a valid, unique product, and you only
state what the test cares about:

    product = ProductBuilder().with_stock(2).create(internal_api)
    product = ProductBuilder().out_of_stock().create(internal_api)
"""
from typing import Self

from faker import Faker

from qa.api import ExternalApi, InternalApi
from qa.assertions import expect_ok
from qa.models import external, internal

fake = Faker()


class ProductBuilder:
    def __init__(self) -> None:
        self._name = f"QA {fake.word().title()} {fake.unique.random_int(1, 10**9)}"
        self._price_cents = fake.random_int(100, 50_000)
        self._stock = 100

    def named(self, name: str) -> Self:
        self._name = name
        return self

    def priced(self, cents: int) -> Self:
        self._price_cents = cents
        return self

    def with_stock(self, stock: int) -> Self:
        self._stock = stock
        return self

    def out_of_stock(self) -> Self:
        return self.with_stock(0)

    def build(self) -> internal.ProductCreate:
        """Only the request body, for tests that send it themselves (e.g. validation tests)."""
        return internal.ProductCreate(name=self._name, price_cents=self._price_cents, stock=self._stock)

    def create(self, api: InternalApi) -> internal.Product:
        """Saves the product and returns it as the API sees it."""
        return expect_ok(api.create_product(self.build()), internal.Product, status=201)


def find_available_products(api: ExternalApi, *, search: str | None = None, limit: int = 20) -> list[external.Product]:
    """Searches the catalogue for products in stock, as a customer would."""
    page = expect_ok(api.list_products(search=search, available=True, limit=limit), external.ProductPage)
    return page.items
