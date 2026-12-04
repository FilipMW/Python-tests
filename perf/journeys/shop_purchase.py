"""The chained shopper journey (your k6 basket-creation scenario), against the shop on perf-lab.

Each iteration: session -> browse the catalogue -> pick available items -> basket -> add items
-> (some users) checkout -> pay. Each step uses data from the step before.

  uv run locust -f perf/journeys/shop_purchase.py --host http://localhost:8001 --headless -u 30 -r 10 -t 1m --p95-ms 300 --max-fail-ratio 0.01

The mix is set in perf/config.py through env vars, e.g. PERF_CONVERSION_RATE=0.6.
"""
import random

from locust import FastHttpUser, between, events, task

from perf import config, thresholds  # noqa: F401  (thresholds registers --p95-ms and friends)
from perf.scenarios import ScenarioShape  # noqa: F401  (load / stress profile when PERF_SCENARIO is set)
from perf.functions import shop
from perf.helpers.random_utils import chance, pick_some

# Business counters, printed at the end (like k6 custom Counters). Locust's own stats cover timings.
funnel = {"journeys": 0, "baskets": 0, "orders": 0, "paid": 0, "declined": 0}


class Shopper(FastHttpUser):
    wait_time = between(1, 3)  # think time between journeys

    def on_start(self) -> None:
        """Once per simulated user (k6: per-VU setup): decide guest vs. customer."""
        self.credentials = shop.register_customer(self.client) if chance(config.LOGIN_CHANCE) else None

    @task
    def purchase_journey(self) -> None:
        funnel["journeys"] += 1
        token = shop.create_session(self.client, self.credentials)
        if not token:
            return

        products = shop.browse_catalogue(self.client, pages=random.randint(1, config.BROWSE_PAGES_MAX))
        picked = pick_some(products, config.BASKET_SIZE_MIN, config.BASKET_SIZE_MAX)
        if not picked:
            return

        basket_id = shop.create_basket(self.client, token)
        if basket_id is None:
            return
        added = [p for p in picked if shop.add_to_basket(self.client, token, basket_id, p["id"], quantity=random.randint(1, 2))]
        if not added:
            return
        funnel["baskets"] += 1

        if not chance(config.CONVERSION_RATE):
            return  # abandoned basket: most real sessions end here

        email = None if self.credentials else f"guest_{random.randint(1, 10**9)}@example.com"
        order_id = shop.checkout(self.client, token, basket_id, email)
        if order_id is None:
            return
        funnel["orders"] += 1

        status = shop.pay(self.client, token, order_id, declined=chance(config.DECLINE_RATE))
        if status:
            funnel[status if status == "declined" else "paid"] += 1


@events.quitting.add_listener
def _print_funnel(**_kwargs) -> None:
    j = max(funnel["journeys"], 1)
    print(
        f"\nfunnel: {funnel['journeys']} journeys -> {funnel['baskets']} baskets ({funnel['baskets'] / j:.0%}) "
        f"-> {funnel['orders']} orders ({funnel['orders'] / j:.0%}) -> {funnel['paid']} paid, {funnel['declined']} declined"
    )
