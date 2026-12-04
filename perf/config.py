"""Run options for the shop journey, read from env vars (your k6 config + .env).

    $env:PERF_LOGIN_CHANCE = "0.5"; uv run locust -f perf/journeys/shop_purchase.py ...
"""
import os


def _float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


STORE_PATH = os.getenv("PERF_STORE_PATH", "/store")   # the external API, under --host

LOGIN_CHANCE = _float("PERF_LOGIN_CHANCE", 0.3)        # share of users who shop logged in (else guest)
CONVERSION_RATE = _float("PERF_CONVERSION_RATE", 0.4)  # share of journeys that go on to buy
DECLINE_RATE = _float("PERF_DECLINE_RATE", 0.05)       # share of payments made with a declined card

BROWSE_PAGES_MAX = _int("PERF_BROWSE_PAGES_MAX", 3)    # catalogue pages viewed per journey: 1..max
BASKET_SIZE_MIN = _int("PERF_BASKET_SIZE_MIN", 1)      # distinct products added per journey
BASKET_SIZE_MAX = _int("PERF_BASKET_SIZE_MAX", 3)
PAGE_SIZE = _int("PERF_PAGE_SIZE", 10)
