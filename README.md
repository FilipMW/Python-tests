# QA playground: a Python testing library, pytest, Locust and Jenkins

A practice project for functional and performance testing in Python. Its core is `src/qa`, a small testing library for a shop with two REST APIs, organised in layers. Every layer has one worked example; the `TODO(you)` comments mark what's left to build.

| What | Where |
|---|---|
| Shop under test: external `/store` and internal `/admin` APIs | `apps/perf-lab/shop.py` |
| perf-lab: endpoints with latency and failures you control | `apps/perf-lab/main.py` |
| RealWorld "Conduit" app (FastAPI + React + Postgres) | `apps/realworld/` |
| OpenAPI specs of both shop APIs (committed) | `schemas/` |
| The testing library | `src/qa/` |
| Tests, one folder per CI stage | `tests/component/`, `tests/e2e/`, `tests/realworld/` |
| Load tests | `perf/` |
| Pipeline and local Jenkins | `Jenkinsfile`, `jenkins/` |

## Quick start

Needs Docker Desktop, Git and [uv](https://docs.astral.sh/uv/). uv installs Python 3.13 itself.

```powershell
bash scripts/setup-apps.sh            # clone the RealWorld apps at pinned commits
docker compose up -d --build --wait   # start everything under test
uv sync                               # .venv with all dependencies, and the qa package itself
uv run python scripts/codegen.py      # generate src/qa/models from schemas/
uv run playwright install chromium
uv run pytest -n auto                 # everything
```

| Service | URL |
|---|---|
| Shop store API (external) | http://localhost:8001/store/docs |
| Shop admin API (internal), header `X-Admin-Key: local-admin-key` | http://localhost:8001/admin/docs |
| perf-lab | http://localhost:8001/docs |
| RealWorld UI / API | http://localhost:4100, http://localhost:8000/api |

Stop with `docker compose down -v`. The shop keeps its data in memory, so restarting it resets the data.

## The library: `src/qa`

| Layer | Does | Worked example | Your TS project |
|---|---|---|---|
| `utils/config.py` | settings from env vars / `.env` (see `.env.example`) | `Settings` | `.env` loading |
| `api/base.py` | httpx client, request/response logging, session tokens (lazy creation, refresh on expiry) | `BaseApi`, `SessionAuth` | `api/base.ts` |
| `api/external.py`, `api/internal.py` | one method per endpoint, returning the raw response | most endpoints; the rest are TODOs | `api/external.ts`, `api/internal.ts` |
| `models/` | Pydantic models generated from `schemas/` (gitignored) | — | `models/` |
| `assertions/` | `expect_ok(resp, Model)` and `expect_error(resp, 409, "code")` | both | custom matchers |
| `builders/` | test data per business area | `ProductBuilder`, `card()`, `address()`; `CustomerBuilder` is yours | `helpers/*` |
| `fixtures/base.py` | clients for both APIs, available everywhere (a pytest plugin) | all | `fixtures/base.ts` |
| `fixtures/checkout.py` | chain `product → basket_with_items → placed_order`, used by one stage only | all | `fixtures/checkout.ts` |
| `reporting/jira.py` | `@pytest.mark.jira("SHOP-101")` → JUnit property + `--jira-results` JSON per issue | all, except the upload | Jira reporter |

A test reads like this:

```python
@pytest.mark.jira("SHOP-201")
def test_guest_pays_for_order(external_api, internal_api, product, placed_order):
    payment = expect_ok(external_api.pay(placed_order.id, card()), external.Payment)
    assert payment.status == "approved"
    order = expect_ok(internal_api.get_order(placed_order.id), internal.Order)
    assert order.status == "paid"
```

### Schemas and models

The specs in `schemas/` are committed, so API changes show up in code review. The models are generated from them:

```powershell
uv run python scripts/codegen.py           # schemas/ -> src/qa/models/
uv run python scripts/codegen.py --fetch   # first download fresh specs from the running shop
```

The models reject unknown fields (`extra="forbid"`), so every `expect_ok` also checks that the response matches the spec.

## Test stages

Each folder in `tests/` is one CI stage and runs as its own pytest process, so one stage's workers never pick up another stage's tests:

| Folder | What | Jenkins |
|---|---|---|
| `tests/component/` | one endpoint at a time; base fixtures only | `-n auto` |
| `tests/e2e/` | full journeys across both APIs; also uses the checkout fixtures | `-n 2` |
| `tests/realworld/` | the earlier REST + Playwright UI examples against RealWorld | API and UI in parallel |

```powershell
uv run pytest tests/component -n auto
uv run pytest tests/e2e -n 2 --jira-results reports/jira.json
uv run pytest tests/realworld/ui --headed --slowmo 300
uv run pytest -k basket -v
```

When a test fails, its HTTP traffic appears under "Captured log call". To print it live, add `--log-cli-level=INFO`.

### Known bugs in RealWorld

The tests found these upstream bugs. The functional ones are strict xfails in `tests/realworld`: if a bug gets fixed, the run fails with `XPASS(strict)` as a reminder to remove the marker.

| Bug | Found by |
|---|---|
| Profile pages are blank: the route `/@:username` doesn't match in React Router v6 | UI test |
| A wrong password blanks the login page: the backend's error format doesn't match the spec, and the frontend crashes on it | UI + API test |
| `articlesCount` is the page size, not the total the spec requires | load test |
| The global feed is sorted oldest-first; the spec says newest first | UI test that broke once the database had more than 10 articles |
| Log-in and sign-up block the server: an `async` handler runs bcrypt synchronously (~140 ms), and every other request queues behind it | load test: p95 2.1 s with one process; mitigated with 4 worker processes (`WEB_CONCURRENCY` in `apps/realworld/docker/backend.Dockerfile`), p95 310 ms |

## Performance tests: `perf/`

Laid out like a k6 project:

| Path | Does |
|---|---|
| `config.py` | run options from env vars: `PERF_LOGIN_CHANCE`, `PERF_CONVERSION_RATE`, `PERF_DECLINE_RATE`, basket size, ... |
| `functions/shop.py`, `functions/realworld.py` | one function per step: request, check, return data for the next step |
| `helpers/random_utils.py` | `chance()`, `pick_some()`, `weighted_choice()` |
| `journeys/` | locustfiles: `shop_purchase.py` and `realworld.py` (chained journeys), `perflab.py` |
| `thresholds.py` | `--p95-ms`, `--p99-ms`, `--max-fail-ratio`, `--min-rps`; a failed threshold gives exit code 1 |

```powershell
# session -> browse -> pick available items -> basket -> add -> (conversion rate) checkout -> pay
uv run locust -f perf/journeys/shop_purchase.py --host http://localhost:8001 --headless -u 30 -r 10 -t 1m --p95-ms 300 --max-fail-ratio 0.01

# log in -> global feed -> open article -> comments -> favourite / follow / comment -> publish -> followed feed
uv run locust -f perf/journeys/realworld.py --host http://localhost:8000 --headless -u 20 -r 5 -t 1m --p95-ms 500 --max-fail-ratio 0.01

# perf-lab: you inject the latency, so you know what Locust should report
uv run locust -f perf/journeys/perflab.py --host http://localhost:8001 --headless -u 50 -r 10 -t 30s --p95-ms 400

# web UI with live charts: drop --headless and open http://localhost:8089
uv run locust -f perf/journeys/shop_purchase.py --host http://localhost:8001
```

Both journeys print a funnel at the end. The RealWorld journey seeds 20 articles in `test_start` (like k6's `setup()`), so a fresh database has something to read. Add `--html reports/perf.html --csv reports/perf` to save results.

If you know k6:

| k6 | Locust |
|---|---|
| `export default function` | `@task` methods on a `FastHttpUser` class |
| VUs, `stages` | `-u` users, `-r` spawn rate per second, or a `LoadTestShape` class |
| per-VU setup | `on_start` |
| `check()` | `with self.client.post(..., catch_response=True) as r: r.failure("...")` |
| request tags | `name="basket:add_item"` |
| custom Counters | plain counters plus an `events.quitting` listener, see `shop_purchase.py` |
| `thresholds` | `perf/thresholds.py` |

Locust runs on gevent, so one process uses only one CPU core. For more load, use `--processes -1`.

## Jenkins

```powershell
docker compose -f jenkins/docker-compose.yml up -d --build
```

Open http://localhost:8080 and log in as `admin` / `admin`. The `qa-playground` job is set up from `jenkins/casc.yaml`. Use **Build with Parameters**. The job clones this repo from a read-only mount, so **it builds only committed changes**.

Pipeline:

1. **Setup:** clone the apps, `uv sync --frozen`, generate the models, install Chromium.
2. **Start apps:** a Docker network for this build only, with no host ports.
3. **Component**, then **E2E**, then **RealWorld examples** (API and UI in parallel). Failed tests mark the build UNSTABLE.
4. **Performance:** three Locust runs with thresholds. A missed threshold fails the build.
5. **post:** JUnit results with Jira properties, `*-jira.json` per stage, HTML reports, artifacts, teardown.

## Exercises

The `TODO(you)` comments in the code, roughly in order:

1. `ExternalApi`: `get_basket`, `remove_item`, `get_order`. `InternalApi`: `list_orders`.
2. `CustomerBuilder` in `src/qa/builders/customer.py`, then an e2e test for a logged-in customer purchase.
3. More component modules: catalogue (search, paging, `available`), sessions, payment.
4. The upload step in `src/qa/reporting/jira.py`.
5. Make a threshold fail on purpose (build with `P95_MS=1`) and watch the Performance stage turn the build red. Then add `/slow` delay to the shop and find the user count where p95 crosses 300 ms.
6. A `LoadTestShape` for a spike test, and a nightly `triggers { cron('H 2 * * *') }` in the Jenkinsfile.
