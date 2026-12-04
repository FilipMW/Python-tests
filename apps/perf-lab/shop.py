"""A small shop with two APIs, the system under test for the qa library.

  /store  external API (customer-facing): sessions, customers, catalogue, basket, checkout, payment
  /admin  internal API (back-office):     products, stock, orders. Needs the X-Admin-Key header.

Each API has its own OpenAPI spec: /store/openapi.json and /admin/openapi.json.
Data lives in memory and is reset when the container restarts.

Rules worth testing:
- Sessions are guest sessions, or customer sessions when email + password are given.
  Tokens expire after SESSION_TTL_SECONDS (401, code "session_expired").
- A basket belongs to the session that created it; other sessions get 404.
- Adding more than the stock gives 409 "insufficient_stock". Stock is checked again at checkout,
  and decremented there.
- Guests must give an email at checkout (422 "email_required").
- Payment: a card number ending in 0002 is declined (like Stripe's test cards). A failed
  payment can be retried; paying a paid order gives 409 "already_paid".
"""
import os
import random
import secrets
import time
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

SESSION_TTL_SECONDS = int(os.getenv("SESSION_TTL_SECONDS", "1800"))
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "local-admin-key")


# ----------------------------------------------------------------------------- errors
class ErrorDetail(BaseModel):
    code: str = Field(examples=["insufficient_stock"])
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message


def _error_json(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def _install_error_handlers(api: FastAPI) -> None:
    @api.exception_handler(ApiError)
    async def _api_error(_: Request, exc: ApiError) -> JSONResponse:
        return _error_json(exc.status, exc.code, exc.message)

    @api.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0]
        field = ".".join(str(p) for p in first["loc"] if p != "body")
        return _error_json(422, "validation_error", f"{field}: {first['msg']}")


def _errors(*statuses: int) -> dict:
    """OpenAPI docs for error responses, so codegen also generates ErrorResponse."""
    return {s: {"model": ErrorResponse} for s in statuses}


# ----------------------------------------------------------------------------- models
class CustomerCreate(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)
    name: str = Field(min_length=1, max_length=100)


class Customer(BaseModel):
    id: int
    email: str
    name: str


class SessionCreate(BaseModel):
    email: str | None = None
    password: str | None = None


class Session(BaseModel):
    token: str
    customer_id: int | None = Field(description="null for a guest session")
    expires_in: int = Field(description="seconds until the token expires")


class Product(BaseModel):
    id: int
    name: str
    price_cents: int
    stock: int
    available: bool


class ProductPage(BaseModel):
    items: list[Product]
    total: int
    limit: int
    offset: int


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    price_cents: int = Field(ge=1)
    stock: int = Field(ge=0)


class StockUpdate(BaseModel):
    stock: int = Field(ge=0)


class BasketItemAdd(BaseModel):
    product_id: int
    quantity: int = Field(ge=1, le=10)


class BasketItem(BaseModel):
    product_id: int
    name: str
    quantity: int
    unit_price_cents: int
    line_total_cents: int


class Basket(BaseModel):
    id: int
    status: Literal["open", "checked_out"]
    items: list[BasketItem]
    total_cents: int


class Address(BaseModel):
    name: str = Field(min_length=1)
    street: str = Field(min_length=1)
    city: str = Field(min_length=1)
    postcode: str = Field(min_length=1)
    country: str = Field(pattern=r"^[A-Z]{2}$", description="ISO 3166-1 alpha-2, e.g. PL")


class CheckoutRequest(BaseModel):
    shipping_address: Address
    email: str | None = Field(default=None, description="required for guest sessions")


class Order(BaseModel):
    id: int
    basket_id: int
    customer_id: int | None
    email: str
    items: list[BasketItem]
    total_cents: int
    status: Literal["awaiting_payment", "paid", "payment_failed"]
    shipping_address: Address


class PaymentRequest(BaseModel):
    method: Literal["card"] = "card"
    card_number: str = Field(pattern=r"^\d{16}$")


class Payment(BaseModel):
    order_id: int
    status: Literal["approved", "declined"]
    reason: str | None = None


# ----------------------------------------------------------------------------- storage
class _Db:
    def __init__(self) -> None:
        self.customers: dict[int, dict] = {}
        self.sessions: dict[str, dict] = {}
        self.products: dict[int, Product] = {}
        self.baskets: dict[int, dict] = {}
        self.orders: dict[int, Order] = {}
        self._ids: dict[str, int] = {}

    def next_id(self, kind: str) -> int:
        self._ids[kind] = self._ids.get(kind, 0) + 1
        return self._ids[kind]

    def add_product(self, name: str, price_cents: int, stock: int) -> Product:
        pid = self.next_id("product")
        self.products[pid] = Product(id=pid, name=name, price_cents=price_cents, stock=stock, available=stock > 0)
        return self.products[pid]


db = _Db()


def _seed() -> None:
    """A catalogue for browsing and load tests. Tests should create their own products."""
    rng = random.Random(42)
    adjectives = ["Classic", "Eco", "Pro", "Mini", "Deluxe", "Smart", "Travel", "Vintage"]
    nouns = ["Mug", "Backpack", "Lamp", "Notebook", "Headphones", "Bottle", "Chair", "Keyboard", "Jacket", "Watch"]
    for i in range(40):
        stock = 0 if i % 8 == 7 else 1000  # every 8th product is out of stock
        db.add_product(f"{rng.choice(adjectives)} {rng.choice(nouns)} {i + 1}", rng.randint(5, 300) * 100 - 1, stock)


_seed()


def _basket_view(basket: dict) -> Basket:
    items = [
        BasketItem(
            product_id=pid,
            name=db.products[pid].name,
            quantity=qty,
            unit_price_cents=db.products[pid].price_cents,
            line_total_cents=qty * db.products[pid].price_cents,
        )
        for pid, qty in basket["items"].items()
    ]
    return Basket(id=basket["id"], status=basket["status"], items=items, total_cents=sum(i.line_total_cents for i in items))


def _get_product(product_id: int) -> Product:
    if product_id not in db.products:
        raise ApiError(404, "product_not_found", f"product {product_id} does not exist")
    return db.products[product_id]


def _set_stock(product: Product, stock: int) -> None:
    product.stock = stock
    product.available = stock > 0


# ----------------------------------------------------------------------------- store (external)
store = FastAPI(
    title="Shop store API (external)",
    version="1.0.0",
    description="Customer-facing API. Authenticate with `Authorization: Bearer <token>` from POST /sessions.",
)
_install_error_handlers(store)


def current_session(authorization: Annotated[str | None, Header()] = None) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise ApiError(401, "unauthorized", "missing Bearer token")
    session = db.sessions.get(authorization.removeprefix("Bearer "))
    if session is None:
        raise ApiError(401, "unauthorized", "unknown token")
    if session["expires_at"] < time.time():
        raise ApiError(401, "session_expired", "session expired, create a new one")
    return session


SessionDep = Annotated[dict, Depends(current_session)]


def _own_basket(basket_id: int, session: dict) -> dict:
    basket = db.baskets.get(basket_id)
    if basket is None or basket["session_token"] != session["token"]:
        raise ApiError(404, "basket_not_found", f"basket {basket_id} does not exist")
    return basket


def _own_order(order_id: int, session: dict) -> Order:
    order = db.orders.get(order_id)
    if order is None or db.baskets[order.basket_id]["session_token"] != session["token"]:
        raise ApiError(404, "order_not_found", f"order {order_id} does not exist")
    return order


@store.post("/customers", status_code=201, response_model=Customer, responses=_errors(409, 422), tags=["customers"])
async def register_customer(body: CustomerCreate) -> Customer:
    if any(c["email"] == body.email.lower() for c in db.customers.values()):
        raise ApiError(409, "email_taken", "a customer with this email already exists")
    cid = db.next_id("customer")
    db.customers[cid] = {"id": cid, "email": body.email.lower(), "name": body.name, "password": body.password}
    return Customer(id=cid, email=body.email.lower(), name=body.name)


@store.post("/sessions", status_code=201, response_model=Session, responses=_errors(401, 422), tags=["sessions"])
async def create_session(body: SessionCreate | None = None) -> Session:
    customer_id = None
    if body and (body.email or body.password):
        match = next((c for c in db.customers.values() if c["email"] == (body.email or "").lower()), None)
        if match is None or match["password"] != body.password:
            raise ApiError(401, "invalid_credentials", "incorrect email or password")
        customer_id = match["id"]
    token = secrets.token_urlsafe(24)
    db.sessions[token] = {"token": token, "customer_id": customer_id, "expires_at": time.time() + SESSION_TTL_SECONDS}
    return Session(token=token, customer_id=customer_id, expires_in=SESSION_TTL_SECONDS)


@store.get("/products", response_model=ProductPage, tags=["catalogue"])
async def list_products(
    search: str | None = None,
    available: bool | None = Query(None, description="true = only products in stock"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> ProductPage:
    items = list(db.products.values())
    if search:
        items = [p for p in items if search.lower() in p.name.lower()]
    if available is not None:
        items = [p for p in items if p.available == available]
    return ProductPage(items=items[offset : offset + limit], total=len(items), limit=limit, offset=offset)


@store.get("/products/{product_id}", response_model=Product, responses=_errors(404), tags=["catalogue"])
async def get_product(product_id: int) -> Product:
    return _get_product(product_id)


@store.post("/baskets", status_code=201, response_model=Basket, responses=_errors(401), tags=["basket"])
async def create_basket(session: SessionDep) -> Basket:
    bid = db.next_id("basket")
    db.baskets[bid] = {"id": bid, "session_token": session["token"], "status": "open", "items": {}}
    return _basket_view(db.baskets[bid])


@store.get("/baskets/{basket_id}", response_model=Basket, responses=_errors(401, 404), tags=["basket"])
async def get_basket(basket_id: int, session: SessionDep) -> Basket:
    return _basket_view(_own_basket(basket_id, session))


@store.post("/baskets/{basket_id}/items", response_model=Basket, responses=_errors(401, 404, 409, 422), tags=["basket"])
async def add_basket_item(basket_id: int, body: BasketItemAdd, session: SessionDep) -> Basket:
    basket = _own_basket(basket_id, session)
    if basket["status"] != "open":
        raise ApiError(409, "basket_closed", "basket is already checked out")
    product = _get_product(body.product_id)
    wanted = basket["items"].get(product.id, 0) + body.quantity
    if wanted > product.stock:
        raise ApiError(409, "insufficient_stock", f"only {product.stock} of product {product.id} in stock")
    basket["items"][product.id] = wanted
    return _basket_view(basket)


@store.delete("/baskets/{basket_id}/items/{product_id}", response_model=Basket, responses=_errors(401, 404, 409), tags=["basket"])
async def remove_basket_item(basket_id: int, product_id: int, session: SessionDep) -> Basket:
    basket = _own_basket(basket_id, session)
    if basket["status"] != "open":
        raise ApiError(409, "basket_closed", "basket is already checked out")
    if product_id not in basket["items"]:
        raise ApiError(404, "item_not_found", f"product {product_id} is not in the basket")
    del basket["items"][product_id]
    return _basket_view(basket)


@store.post("/baskets/{basket_id}/checkout", status_code=201, response_model=Order, responses=_errors(401, 404, 409, 422), tags=["checkout"])
async def checkout(basket_id: int, body: CheckoutRequest, session: SessionDep) -> Order:
    basket = _own_basket(basket_id, session)
    if basket["status"] != "open":
        raise ApiError(409, "basket_closed", "basket is already checked out")
    if not basket["items"]:
        raise ApiError(409, "basket_empty", "cannot check out an empty basket")
    if session["customer_id"] is not None:
        email = db.customers[session["customer_id"]]["email"]
    elif body.email:
        email = body.email.lower()
    else:
        raise ApiError(422, "email_required", "guest checkout needs an email")
    for pid, qty in basket["items"].items():  # check everything first, then decrement: all or nothing
        if qty > db.products[pid].stock:
            raise ApiError(409, "insufficient_stock", f"only {db.products[pid].stock} of product {pid} in stock")
    for pid, qty in basket["items"].items():
        _set_stock(db.products[pid], db.products[pid].stock - qty)
    view = _basket_view(basket)
    basket["status"] = "checked_out"
    oid = db.next_id("order")
    db.orders[oid] = Order(
        id=oid,
        basket_id=basket_id,
        customer_id=session["customer_id"],
        email=email,
        items=view.items,
        total_cents=view.total_cents,
        status="awaiting_payment",
        shipping_address=body.shipping_address,
    )
    return db.orders[oid]


@store.get("/orders/{order_id}", response_model=Order, responses=_errors(401, 404), tags=["checkout"])
async def get_order(order_id: int, session: SessionDep) -> Order:
    return _own_order(order_id, session)


@store.post("/orders/{order_id}/payment", response_model=Payment, responses=_errors(401, 404, 409, 422), tags=["payment"])
async def pay_order(order_id: int, body: PaymentRequest, session: SessionDep) -> Payment:
    order = _own_order(order_id, session)
    if order.status == "paid":
        raise ApiError(409, "already_paid", "order is already paid")
    if body.card_number.endswith("0002"):
        order.status = "payment_failed"
        return Payment(order_id=order_id, status="declined", reason="card_declined")
    order.status = "paid"
    return Payment(order_id=order_id, status="approved")


# ----------------------------------------------------------------------------- admin (internal)
admin = FastAPI(
    title="Shop admin API (internal)",
    version="1.0.0",
    description="Back-office API. Authenticate with the `X-Admin-Key` header.",
)
_install_error_handlers(admin)


def require_admin(x_admin_key: Annotated[str | None, Header()] = None) -> None:
    if x_admin_key != ADMIN_API_KEY:
        raise ApiError(401, "unauthorized", "missing or wrong X-Admin-Key")


admin.router.dependencies.append(Depends(require_admin))


@admin.post("/products", status_code=201, response_model=Product, responses=_errors(401, 422), tags=["products"])
async def admin_create_product(body: ProductCreate) -> Product:
    return db.add_product(body.name, body.price_cents, body.stock)


@admin.put("/products/{product_id}/stock", response_model=Product, responses=_errors(401, 404, 422), tags=["products"])
async def admin_set_stock(product_id: int, body: StockUpdate) -> Product:
    product = _get_product(product_id)
    _set_stock(product, body.stock)
    return product


@admin.get("/orders", response_model=list[Order], responses=_errors(401), tags=["orders"])
async def admin_list_orders(email: str | None = None, status: str | None = None) -> list[Order]:
    orders = list(db.orders.values())
    if email:
        orders = [o for o in orders if o.email == email.lower()]
    if status:
        orders = [o for o in orders if o.status == status]
    return orders


@admin.get("/orders/{order_id}", response_model=Order, responses=_errors(401, 404), tags=["orders"])
async def admin_get_order(order_id: int) -> Order:
    if order_id not in db.orders:
        raise ApiError(404, "order_not_found", f"order {order_id} does not exist")
    return db.orders[order_id]
