"""Run options for the load tests, read from env vars (your k6 config + .env).

    $env:PERF_SCENARIO = "stress"; $env:PERF_LOGIN_CHANCE = "0.5"; uv run locust -f perf/journeys/shop_purchase.py ...
"""
import os


def _float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


# --- Scenario (perf/scenarios.py) ------------------------------------------------------
SCENARIO = os.getenv("PERF_SCENARIO") or None   # load | stress; unset = plain -u / -r / -t
USERS = _int("PERF_USERS", 20)                   # normal load; scenario stages are multiples of it
DURATION = os.getenv("PERF_DURATION") or None    # e.g. 90s, 5m, 1h30m; unset = the scenario's default

# --- Shop journey (perf/journeys/shop_purchase.py) --------------------------------------
STORE_PATH = os.getenv("PERF_STORE_PATH", "/store")   # the external API, under --host

LOGIN_CHANCE = _float("PERF_LOGIN_CHANCE", 0.3)        # share of users who shop logged in (else guest)
CONVERSION_RATE = _float("PERF_CONVERSION_RATE", 0.4)  # share of journeys that go on to buy
DECLINE_RATE = _float("PERF_DECLINE_RATE", 0.05)       # share of payments made with a declined card

BROWSE_PAGES_MAX = _int("PERF_BROWSE_PAGES_MAX", 3)    # catalogue pages viewed per journey: 1..max
BASKET_SIZE_MIN = _int("PERF_BASKET_SIZE_MIN", 1)      # distinct products added per journey
BASKET_SIZE_MAX = _int("PERF_BASKET_SIZE_MAX", 3)
PAGE_SIZE = _int("PERF_PAGE_SIZE", 10)

# --- RealWorld reader journey (perf/journeys/realworld.py) -----------------------------
RW_SEED_ARTICLES = _int("PERF_RW_SEED_ARTICLES", 20)        # articles created in test_start, so the feed isn't empty
RW_FEED_PAGES_MAX = _int("PERF_RW_FEED_PAGES_MAX", 2)       # global feed pages viewed per journey: 1..max
RW_FAVORITE_CHANCE = _float("PERF_RW_FAVORITE_CHANCE", 0.3) # reader favourites the article
RW_FOLLOW_CHANCE = _float("PERF_RW_FOLLOW_CHANCE", 0.2)     # reader follows its author
RW_COMMENT_CHANCE = _float("PERF_RW_COMMENT_CHANCE", 0.25)  # reader comments on it
RW_PUBLISH_CHANCE = _float("PERF_RW_PUBLISH_CHANCE", 0.1)   # reader also publishes an article of their own
