# QA playground: a Python testing library, pytest, Locust and Jenkins

A practice project for functional and performance testing in Python. Its core is `src/qa`, a small testing library for two apps under test, organised in layers: a shop with two REST APIs, and the RealWorld blogging app (REST API + React UI). Every layer has one worked example; the `TODO(you)` comments mark what's left to build.

| What | Where |
|---|---|
| Shop under test: external `/store` and internal `/admin` APIs | `apps/perf-lab/shop.py` |
| perf-lab: endpoints with latency and failures you control | `apps/perf-lab/main.py` |
| RealWorld "Conduit" app (FastAPI + React + Postgres) | `apps/realworld/` |
| OpenAPI specs of both shop APIs (committed) | `schemas/` |
| The testing library | `src/qa/` |
| Tests: one folder per CI stage, then per app | `tests/component/`, `tests/e2e/` |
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
| `api/conduit.py` | the RealWorld API, same pattern; `Token` auth instead of sessions | all endpoints | — |
| `models/` | Pydantic models generated from `schemas/` (gitignored) | — | `models/` |
| `assertions/` | `expect_ok(resp, Model)` and `expect_error(resp, 409, "code")` | both | custom matchers |
| `builders/` | test data per business area | `ProductBuilder`, `card()`, `address()`, `new_user()`, `new_article()`; `CustomerBuilder` is yours | `helpers/*` |
| `fixtures/base.py` | clients for both APIs, available everywhere (a pytest plugin) | all | `fixtures/base.ts` |
| `fixtures/checkout.py` | chain `product → basket_with_items → placed_order`, used by one stage only | all | `fixtures/checkout.ts` |
| `fixtures/conduit.py`, `fixtures/conduit_ui.py` | RealWorld chain `api → user → auth_api → article`, more users with `conduit_api_factory` / `other_api`, and `logged_in_page` | all | — |
| `pages/` | RealWorld page objects, shared by the component and e2e UI tests | `LoginPage`, `EditorPage` | page objects |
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

The first folder level is the CI stage, the second the app. Every leaf folder runs as its own pytest process (a parallel branch in Jenkins), so one folder's workers never pick up another folder's tests:

```
tests/
  component/                 one endpoint or one action at a time, plus edge cases
    shop/                    basket
    realworld/api/           users, profiles, articles, comments, favourites, feed, tags
    realworld/ui/            login, editor, profile
  e2e/                       whole user paths: each step uses what the step before returned
    shop/                    checkout and payment across both shop APIs
    realworld/api/           author path (worked example), social and reader paths (TODO)
    realworld/ui/            new user's first session (TODO)
```

| Stage | Jenkins branches and workers |
|---|---|
| Component | shop `-n auto`, RealWorld API `-n 4`, RealWorld UI `-n 2` |
| E2E | shop `-n 2`, RealWorld API `-n 2`, RealWorld UI `-n 1` |

Feature fixtures are opted into per folder in `conftest.py` (`qa.fixtures.checkout` for shop e2e, `qa.fixtures.conduit` for RealWorld). Tests under an `api/` folder get the `api` marker and tests under `ui/` the `ui` marker automatically (`tests/conftest.py`).

```powershell
uv run pytest tests/component -n auto
uv run pytest tests/e2e/shop -n 2 --jira-results reports/jira.json
uv run pytest tests/component/realworld/ui --headed --slowmo 300
uv run pytest -m "not ui" -n auto
uv run pytest -k favorite -v
```

When a test fails, its HTTP traffic appears under "Captured log call". To print it live, add `--log-cli-level=INFO`.

### Known bugs in RealWorld

The tests found these upstream bugs. The functional ones are strict xfails in `tests/component/realworld`, next to the feature they break: if a bug gets fixed, the run fails with `XPASS(strict)` as a reminder to remove the marker.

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
| `config.py` | run options from env vars: `PERF_SCENARIO`, `PERF_USERS`, `PERF_DURATION`, `PERF_LOGIN_CHANCE`, `PERF_CONVERSION_RATE`, ... |
| `scenarios.py` | load profiles: `load` and `stress`, chosen with `PERF_SCENARIO` |
| `functions/shop.py`, `functions/realworld.py` | one function per step: request, check, return data for the next step |
| `helpers/` | `chance()`, `pick_some()`, `weighted_choice()`; statistics per stage |
| `journeys/` | locustfiles: `shop_purchase.py` and `realworld.py` (chained journeys), `perflab.py` |
| `thresholds.py` | `--p95-ms`, `--p99-ms`, `--max-fail-ratio`, `--min-rps`; a failed threshold gives exit code 1 |

### Scenarios

`PERF_USERS` is your normal load (1x) and `PERF_DURATION` the length of the whole run; a scenario's stages are multiples and shares of them.

| `PERF_SCENARIO` | Stages | Thresholds checked on |
|---|---|---|
| `load` (default 1m) | ramp up to 1x, hold, ramp down | the whole run |
| `stress` (default 4m) | 1x, 2x, 3x, 4x, back to 1x ("recovery") | the recovery stage: slow at 4x is expected, still slow afterwards is the bug |

Both print a table per stage (users, requests, rps, p95, p99, failures) and the **breaking point**: the first stage that missed a threshold. Without `PERF_SCENARIO`, Locust's own `-u -r -t` apply.

```powershell
# load: shop journey, session -> browse -> pick available items -> basket -> add -> (conversion rate) checkout -> pay
$env:PERF_SCENARIO = "load"
uv run locust -f perf/journeys/shop_purchase.py --host http://localhost:8001 --headless --p95-ms 300 --max-fail-ratio 0.01

# stress: RealWorld journey, log in -> global feed -> article -> comments -> favourite / follow / comment -> publish -> followed feed
$env:PERF_SCENARIO = "stress"; $env:PERF_USERS = "20"; $env:PERF_DURATION = "4m"
uv run locust -f perf/journeys/realworld.py --host http://localhost:8000 --headless --p95-ms 500 --max-fail-ratio 0.01

# no scenario: plain users / spawn rate / time. perf-lab: you inject the latency, so you know what Locust should report
Remove-Item Env:PERF_SCENARIO
uv run locust -f perf/journeys/perflab.py --host http://localhost:8001 --headless -u 50 -r 10 -t 30s --p95-ms 400

# web UI with live charts: drop --headless and open http://localhost:8089
uv run locust -f perf/journeys/shop_purchase.py --host http://localhost:8001
```

What stress found on RealWorld (20 users = 1x, 4 backend workers): throughput levels off at ~100 requests/s from 3x on, while p95 climbs to ~1.8 s at 4x; back at 1x it recovers to ~300 ms. The 1x stage itself sits near the 500 ms limit, because every new user signs up (bcrypt) during the ramp.

Both journeys print a funnel at the end. The RealWorld journey seeds 20 articles in `test_start` (like k6's `setup()`), so a fresh database has something to read. Add `--html reports/perf.html --csv reports/perf` to save results.

If you know k6:

| k6 | Locust |
|---|---|
| `export default function` | `@task` methods on a `FastHttpUser` class |
| VUs | `-u` users, `-r` spawn rate per second |
| `scenarios` with `ramping-vus` `stages`, `-e SCENARIO=stress` | a `LoadTestShape` class: `perf/scenarios.py`, `PERF_SCENARIO=stress` |
| per-VU setup | `on_start` |
| `check()` | `with self.client.post(..., catch_response=True) as r: r.failure("...")` |
| request tags | `name="basket:add_item"` |
| custom Counters | plain counters plus an `events.quitting` listener, see `shop_purchase.py` |
| `thresholds` | `perf/thresholds.py` |

Locust runs on gevent, so one process uses only one CPU core. For more load, use `--processes -1` (without `PERF_SCENARIO`: the per-stage statistics are kept per process).

## Jenkins

```powershell
docker compose -f jenkins/docker-compose.yml up -d --build
```

Open http://localhost:8080 and log in as `admin` / `admin`. The `qa-playground` job is set up from `jenkins/casc.yaml`. Use **Build with Parameters**. The job clones this repo from a read-only mount, so **it builds only committed changes**.

Pipeline:

1. **Setup:** clone the apps, `uv sync --frozen`, generate the models, install Chromium.
2. **Start apps:** a Docker network for this build only, with no host ports.
3. **Component**, then **E2E**: each has parallel branches for shop, RealWorld API and RealWorld UI. Failed tests mark the build UNSTABLE.
4. **Performance:** three Locust runs with the `PERF_SCENARIO` you picked (`load` or `stress`) and thresholds. A missed threshold fails the build.
5. **post:** JUnit results with Jira properties, `*-jira.json` per stage, HTML reports, artifacts, teardown.

## Exercises

The `TODO(you)` comments in the code, roughly in order:

1. `ExternalApi`: `get_basket`, `remove_item`, `get_order`. `InternalApi`: `list_orders`.
2. `CustomerBuilder` in `src/qa/builders/customer.py`, then an e2e test for a logged-in customer purchase.
3. More component tests: for the shop, catalogue (search, paging, `available`), sessions, payment; for RealWorld, the `TODO(you)` list at the top of each module in `tests/component/realworld/`.
4. The RealWorld e2e paths: `test_social_journey.py`, `test_reader_journey.py`, and the UI path `test_new_user_journey.py` (with new page objects).
5. The upload step in `src/qa/reporting/jira.py`.
6. Make a threshold fail on purpose (build with `P95_MS=1`) and watch the Performance stage turn the build red. Then add `/slow` delay to the shop and find the user count where p95 crosses 300 ms.
7. Stress RealWorld with `WEB_CONCURRENCY=1` and with `4`, and compare the breaking points. Then add a `spike` scenario to `perf/scenarios.py` (1x, a sudden 5x for a short while, back to 1x), and a nightly `triggers { cron('H 2 * * *') }` in the Jenkinsfile.
