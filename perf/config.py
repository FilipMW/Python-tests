"""Run options for the load tests, read from env vars (the k6 way: config + .env).

    $env:PERF_SCENARIO = "stress"; $env:PERF_RW_COMMENT_CHANCE = "0.5"; uv run locust -f perf/journeys/realworld.py ...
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

# --- RealWorld reader journey (perf/journeys/realworld.py) -----------------------------
RW_SEED_ARTICLES = _int("PERF_RW_SEED_ARTICLES", 20)        # articles created in test_start, so the feed isn't empty
RW_FEED_PAGES_MAX = _int("PERF_RW_FEED_PAGES_MAX", 2)       # global feed pages viewed per journey: 1..max
RW_FAVORITE_CHANCE = _float("PERF_RW_FAVORITE_CHANCE", 0.3) # reader favourites the article
RW_FOLLOW_CHANCE = _float("PERF_RW_FOLLOW_CHANCE", 0.2)     # reader follows its author
RW_COMMENT_CHANCE = _float("PERF_RW_COMMENT_CHANCE", 0.25)  # reader comments on it
RW_PUBLISH_CHANCE = _float("PERF_RW_PUBLISH_CHANCE", 0.1)   # reader also publishes an article of their own
